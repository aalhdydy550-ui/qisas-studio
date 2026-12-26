#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""studio — خط إنتاج موحّد لفيديوهات القصص.

المعمارية (طبقة تنسيق فقط — لا كود منسوخ من الأدوات الثلاث):
  OmniRoute  (الذكاء: سيناريو/هوك/عناوين عبر نماذج مجانية)
      ↓
  OpenMontage (الإنتاج: بحث، سيناريو، سرد Piper، صور، تركيب)
      ↓
  Concat     (التجميع النهائي القابل للتعديل + التصدير — الافتراضي)
  headless-editor (تجميع بديل عبر `editor.py render` — اختياري)

الأوامر:
  studio.py status
  studio.py doctor [--fix]   # فحص بيئة studio (PASS/FAIL صادق)
  studio.py run --demo       # القصة التجريبية المدمجة (مسار مجاني فقط)
  studio.py publish --video F --title T [--caption C] [--dry-run]
      # نشر فيديو على صفحة فيسبوك (Reel) ويوتيوب (Data API v3)
  studio.py publish --preflight --video F --title T
      # فحص ما قبل النشر على يوتيوب فقط: التوكن + جلسة رفع
      # قابلة للاستئناف بلا إرسال أي بايت وبلا نشر
  studio.py version
      # إصدار studio + حالة البعيد من سجل المزامنة المحلي
  studio.py debug-config [--profile NAME] [--set KEY=VALUE ...]
      # الإعداد الفعّال ومصدر كل قيمة (قراءة فقط — بلا أي تنفيذ)
  studio.py youtube-auth     # تبادل OAuth ليوتيوب لمرة واحدة
  studio.py script   --story NAME [--allow-fallback]
  studio.py produce  --project NAME [--run RUN_ID]
  studio.py assemble --run RUN_ID [--out PATH] [--backend concat|headless|mlt]
      [--size WxH] [--no-watermark] [--cards-dir DIR] — شعار الصفحة تلقائي، وبطاقات
      # الاقتباس الختامية (3×3 ثوانٍ) إن أُعطي مجلدها.
  studio.py quote-cards --ibra TEXT --hikma TEXT --mawiza TEXT
      [--mawiza-source TEXT] --out-dir DIR
      # توليد بطاقات الاقتباس الثلاث (عبرة/حكمة/موعظة) 720×1280.
  studio.py thumbnail --video PATH --hook TEXT [--time SEC] [--out PATH]
  studio.py whisper-ass --audio PATH --out PATH [--model small]
      # كابشنات من faster-whisper (خيار تجريبي — انظر WHISPER-TEST.md)
  studio.py run      --story NAME --project NAME [--out PATH] [--allow-fallback] [--dry-run] [--backend concat|headless|mlt] [--size WxH]
      [--lang ar|en] [--voice NAME]
      # المقاس الافتراضي 720×1280 (عمودي)؛ --size 1280x720 للأفقي
      # (الفيديو الطويل الأسبوعي ليوتيوب).
  studio.py long-video --out PATH --title TITLE [--story NAME | --project NAME
      | --run RUN_ID | --chapter-dir DIR | --chapter-text TITLE --text-file FILE
      --cover IMG ...] [--chapters-file FILE] [--music PATH] [--atempo X]
      [--motion clips|still|kenburns|youtube-long] [--motion-manifest FILE]
      [--motion-dir DIR] [--improve-motion] [--lang ar|en] [--voice NAME]
      # فيديو طويل أفقي 1280×720 (8–12 دقيقة) من عدة قصص: مقدمة بهوك
      # + فصل لكل قصة (بطاقة عنوان + محتوى بعبرته) + خاتمة باشتراك واحد.
      # --motion الافتراضي still: صور ثابتة بلا تحرك
      # (إلغاء التحرك 2026-12-17)؛ kenburns خيار صريح فقط؛ clips = مقاطع حركة مولّدة من مانيفست
      # الحركة (--motion-manifest) مع رجوع لصورة ثابتة بلا Ken Burns
      # عند غياب المقاطع — خيار صريح فقط؛ still = صور ثابتة بلا أي
      # حركة؛ youtube-long = مثل clips لكن الصور الاحتياطية 2.5 ثانية
      # بدل 5 (إيقاع القطع السريع في قصص يوتيوب الطويلة) وبلا Ken Burns
      # أبدًا. --improve-motion يبدّل صور الفصول بمقاطع مولّدة من
      # المانيفست (مع إعادة استخدام الإطارات المجمّدة).
      # فيديو طويل أفقي 1280×720 (8–12 دقيقة) من عدة قصص: مقدمة بهوك
      # + فصل لكل قصة (بطاقة عنوان + محتوى بعبرته) + خاتمة باشتراك واحد.
      # سرد Piper مقسّم، كتابة كلمة-بكلمة، شعار الصفحة تلقائي، وبلا
      # بطاقات اقتباس أبدًا. ينتج أيضًا طوابع الفصول ووصف يوتيوب.
  studio.py long-narration --text TEXT | --text-file FILE --out WAV
      [--gap SEC] [--atempo X] [--lang ar|en] [--voice NAME]
      # سرد طويل مقسّم بصوت Piper (رجل) — نص طويل إلى WAV واحد
      # بفواصل صمت بين الجمل، مع أزمنة كل جملة.
  studio.py quick "عنوان القصة" [--lang ar|en] [--voice NAME] [--out PATH]
      [--allow-fallback] [--dry-run] [--publish]
      # أمر واحد بلا أسئلة: عنوان ← قصة قصيرة بصيغة الاستوديو
      # (هوك صادم جملة واحدة + عبرة + سؤال ختامي محيّر) عبر LLM
      # بالموجّه حسب اللغة، مع رجوع لقالب مدمج عند غياب LLM فقط
      # مع --allow-fallback؛ سرد Piper (رجل) + صور ثابتة بحركة
      # Ken Burns خفيفة عبر المسار السريع (بلا انتظار GPU) +
      # تجميع؛ وبلا نشر تلقائي — النشر فقط مع --publish الصريح.
  studio.py expand-motion-prompts --prompts FILE --out FILE
      # وسّع موجّهات حركة قصيرة إلى موجّهات مفصلة (عبر
      # lib.prompt_expand.expand_motion_prompts)؛ وأي موجّه
      # فشل توسيعه يُحفظ بأصله في الناتج مع سبب الرجوع؛
      # ويُطبع ملخص عربي بعد الكتابة. أمر صريح فقط — لا
      # يُستدعى تلقائيًا من أي مسار قائم.
  studio.py run-queue [--limit N] [--continue-on-error] [--dry-run]
      # دفعة جماعية من ملف الطابور: القصص الجاهزة فقط (مشروع
      # OpenMontage موجود) تُشغَّل بالتتابع؛ بلا مشروع تُتخطى.
  studio.py batch --count N [--source veo|openmontage] [--execute]
      # دفعة جماعية (الجولة 7): القصص التالية من الطابور في تشغيل
      # واحد — إنتاج + فحص + مصغرة + سجل؛ افتراضيًا وضع تجريبي.
  studio.py scene-plan --story N [--clips 5]
      # خطة مشاهد Veo مكتوبة قبل أي إنفاق (موجهات + وحدات) مع
      # فحص السقف — الجولة 7.
  studio.py tiktok-auth [--token TOKEN] / instagram-auth [--token TOKEN]
      # خطوات ربط TikTok/Instagram يدويًا + حفظ التوكن (600).
  studio.py tiktok-bundle --video F --title T [--caption C] [--dry-run]
      # حزمة رفع TikTok لمهمة متصفح (كابشن + خطوات — بلا نشر).
  studio.py tiktok-status
      # حالة إعداد TikTok (قراءة فقط، بلا شبكة).
  studio.py analyze --dna --video F [--title T] [--hook H]
      # تحليل DNA الفيروسي (الجولة 7): درجة الهوك 0–10 + الإيقاع
      # + الصمت + كثافة الكلمات + حكم مربوط بالأرقام الحقيقية.
  studio.py analyze-ref --url URL
      # تحليل فيديو مرجعي (بيانات + تفريغ + هوك/إيقاع/ختام) — تحليل
      # خاص فقط، بلا إعادة نشر أو توزيع (انظر README).
  studio.py ideas [--count N] [--theme THEME] [--add N]
      # مولّد أفكار قصص بأسلوب الصفحة (النموذج أولًا، والبنك
      # المحلي بديلًا) مع منع تكرار أي عنوان في الطابور.
  studio.py daily [--slot morning|evening] [--execute]
      # أمر اليوم الواحد: إنتاج + فحص + مصغرة + نشر المنصتين +
      # نص أول تعليق. افتراضيًا --dry-run (خطة بلا تنفيذ).
  studio.py ab --video F [--hook-a A --hook-b B]
      # اختبار A/B: هوكان ومصغرتان + سجل الزوج في runs/ab-*.
  studio.py ab-results [--ab-file FILE]
      # قارن مشاهدات النسختين (فيسبوك + يوتيوب).
  studio.py update [--dry-run]
      # جلب آخر إصدار من GitHub وتطبيق الملفات المتغيرة
      # (مع نسخة احتياطية؛ والملفات المحمية لا تُمسّ).
  studio.py backup [--out-dir DIR]
      # نسخة احتياطية zip: الإعداد + الطابور + الطلبات + السجلات.
  studio.py balance [--balance N] [--renew DATE]
      # توقع رصيد Veo بالأيام — من الرصيد المسجَّل (ليس حيًا).

الخطوات تعمل بالتتابع (الجهاز محدود: 1.5 وحدة CPU و~6 جيجا رام بلا
كارت شاشة). خادم OmniRoute يبقى شغالًا على loopback (127.0.0.1:20128)
لأن أمر `chat` يحتاجه — هو مجرد عميل HTTP للخادم، وبدونه يفشل
بصمت (عيب 2026-11-21، انظر _ensure_omniroute_server).
"""
import argparse
import contextlib
import copy
import datetime
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
# --- استيراد كسول (بند UX 7) -----------------------------------
# كان بدء كل أمر يستورد 97 وحدة lib + urllib.request (~95ms
# تراكميًا وحده: email/ssl/http) قبل أي عمل — أرضية ~0.45ث
# حتى لـversion/--help. الآن كل اسم وحدة وكيل كسول يستورد
# وحدته عند أول لمس لخاصية ثم يستبدل نفسه بالوحدة الحقيقية
# في globals (فالهوية والـmonkeypatch على الوحدة يعملان كما
# قبل بعد أول لمس؛ وpatch.object(studio.<lib>, ...) يفوَّض
# للوحدة الحقيقية). PEP 562 (__getattr__ على الوحدة) لا
# يكفي: لا يُستشار عند بحث اسم عام داخل الدوال.
import importlib as _importlib


class _LazyModule:
    """وكيل وحدة: الاستيراد عند أول خاصية، ثم الوحدة نفسها."""

    __slots__ = ("_lazy_name", "_lazy_alias", "_lazy_bind",
                 "_lazy_module")

    def __init__(self, name, alias, bind=None):
        object.__setattr__(self, "_lazy_name", name)
        object.__setattr__(self, "_lazy_alias", alias)
        object.__setattr__(self, "_lazy_bind", bind or name)
        object.__setattr__(self, "_lazy_module", None)

    def _load(self):
        module = object.__getattribute__(self, "_lazy_module")
        if module is None:
            _importlib.import_module(
                object.__getattribute__(self, "_lazy_name"))
            module = _importlib.import_module(
                object.__getattribute__(self, "_lazy_bind"))
            object.__setattr__(self, "_lazy_module", module)
            globals()[object.__getattribute__(
                self, "_lazy_alias")] = module
        return module

    def __getattr__(self, item):
        return getattr(self._load(), item)

    def __setattr__(self, item, value):
        setattr(self._load(), item, value)

    def __delattr__(self, item):
        delattr(self._load(), item)

    def __dir__(self):
        return dir(self._load())

    def __repr__(self):
        module = object.__getattribute__(self, "_lazy_module")
        if module is None:
            return "<lazy module %r (not loaded)>" % (
                object.__getattribute__(self, "_lazy_name"),)
        return repr(module)


# urllib.request وحده أثقل استيراد مفرد؛ الاسم العام يبقى
# حزمة urllib (urllib.request.X كما قبل تمامًا).
urllib = _LazyModule("urllib.request", "urllib", bind="urllib")
ab_lib = _LazyModule('lib.ab', 'ab_lib')
omniroute_client = _LazyModule('lib.omniroute_client', 'omniroute_client')
llm_state = _LazyModule('lib.llm_state', 'llm_state')
openmontage_stage = _LazyModule('lib.openmontage_stage', 'openmontage_stage')
concat_mcp = _LazyModule('lib.concat_mcp', 'concat_mcp')
headless_stage = _LazyModule('lib.headless_stage', 'headless_stage')
autoedit = _LazyModule('lib.autoedit', 'autoedit')
moviepy_fx = _LazyModule('lib.moviepy_fx', 'moviepy_fx')
capite_captions = _LazyModule('lib.capite_captions', 'capite_captions')
latin_captions = _LazyModule('lib.latin_captions', 'latin_captions')
trim = _LazyModule('lib.trim', 'trim')
mlt_stage = _LazyModule('lib.mlt_stage', 'mlt_stage')
thumbnail = _LazyModule('lib.thumbnail', 'thumbnail')
whisper_captions = _LazyModule('lib.whisper_captions', 'whisper_captions')
ref_analyzer = _LazyModule('lib.ref_analyzer', 'ref_analyzer')
watermark = _LazyModule('lib.watermark', 'watermark')
long_narration = _LazyModule('lib.long_narration', 'long_narration')
audiobook = _LazyModule('lib.audiobook', 'audiobook')
long_video = _LazyModule('lib.long_video', 'long_video')
motion_clips = _LazyModule('lib.motion_clips', 'motion_clips')
doctor = _LazyModule('lib.doctor', 'doctor')
protect_lib = _LazyModule('lib.protect', 'protect_lib')
demo = _LazyModule('lib.demo', 'demo')
publish = _LazyModule('lib.publish', 'publish')
queue_lib = _LazyModule('lib.queue', 'queue_lib')
queue_check = _LazyModule('lib.queue_check', 'queue_check')
first_scene = _LazyModule('lib.first_scene', 'first_scene')
run_record = _LazyModule('lib.run_record', 'run_record')
run_resume = _LazyModule('lib.run_resume', 'run_resume')
manifest_lib = _LazyModule('lib.manifest', 'manifest_lib')
redub_lib = _LazyModule('lib.redub', 'redub_lib')
coverage_lib = _LazyModule('lib.coverage', 'coverage_lib')
autoweek = _LazyModule('lib.autoweek', 'autoweek')
analyze = _LazyModule('lib.analyze', 'analyze')
insights = _LazyModule('lib.insights', 'insights')
help_ar = _LazyModule('lib.help_ar', 'help_ar')
license_lib = _LazyModule('lib.license', 'license_lib')
star_gate_lib = _LazyModule('lib.star_gate', 'star_gate_lib')
request_flow = _LazyModule('lib.request_flow', 'request_flow')
check_lib = _LazyModule('lib.check', 'check_lib')
narration_gate_lib = _LazyModule('lib.narration_gate', 'narration_gate_lib')
fix_audio_lib = _LazyModule('lib.fix_audio', 'fix_audio_lib')
lut_grade_lib = _LazyModule('lib.lut_grade', 'lut_grade_lib')
openreel_lib = _LazyModule('lib.openreel_render', 'openreel_lib')
init_wizard = _LazyModule('lib.init_wizard', 'init_wizard')
ideas = _LazyModule('lib.ideas', 'ideas')
daily = _LazyModule('lib.daily', 'daily')
update_backup = _LazyModule('lib.update_backup', 'update_backup')
balance_lib = _LazyModule('lib.balance', 'balance_lib')
run_log_lib = _LazyModule('lib.run_log', 'run_log_lib')
stage_cache_lib = _LazyModule('lib.stage_cache', 'stage_cache_lib')
batch_lib = _LazyModule('lib.batch', 'batch_lib')
dna_lib = _LazyModule('lib.dna', 'dna_lib')
avatar_job_lib = _LazyModule('lib.avatar_job', 'avatar_job_lib')
avatar_profiles_lib = _LazyModule('lib.avatar_profiles', 'avatar_profiles_lib')
audio_profile_lib = _LazyModule('lib.audio_profile', 'audio_profile_lib')
scene_plan_lib = _LazyModule('lib.scene_plan', 'scene_plan_lib')
social_lib = _LazyModule('lib.social_publish', 'social_lib')
tiktok_lib = _LazyModule('lib.tiktok_publish', 'tiktok_lib')
tiktok_long_lib = _LazyModule('lib.tiktok_long', 'tiktok_long_lib')
ass_shaping_lib = _LazyModule('lib.ass_shaping', 'ass_shaping_lib')
script_meta_lib = _LazyModule('lib.script_meta', 'script_meta_lib')
schedule_watch_lib = _LazyModule('lib.schedule_watch', 'schedule_watch_lib')
publish_meta_lib = _LazyModule('lib.publish_meta', 'publish_meta_lib')
story_templates_lib = _LazyModule('lib.story_templates', 'story_templates_lib')
job_registry_lib = _LazyModule('lib.job_registry', 'job_registry_lib')
shorts_cut_lib = _LazyModule('lib.shorts_cut', 'shorts_cut_lib')
avatar_aspect_lib = _LazyModule('lib.avatar_aspect', 'avatar_aspect_lib')
cost_ledger_lib = _LazyModule('lib.cost_ledger', 'cost_ledger_lib')
i18n_lib = _LazyModule('lib.i18n', 'i18n_lib')
profiles_lib = _LazyModule('lib.profiles', 'profiles_lib')
channel_audit_lib = _LazyModule('lib.channel_audit', 'channel_audit_lib')
hook_panel_lib = _LazyModule('lib.hook_panel', 'hook_panel_lib')
retention_read_lib = _LazyModule('lib.retention_read', 'retention_read_lib')
seo_check_lib = _LazyModule('lib.seo_check', 'seo_check_lib')
title_lint_lib = _LazyModule('lib.title_lint', 'title_lint_lib')
viral_rank_lib = _LazyModule('lib.viral_rank', 'viral_rank_lib')
trend_scout_lib = _LazyModule('lib.trend_scout', 'trend_scout_lib')
scene_shorts_lib = _LazyModule('lib.scene_shorts', 'scene_shorts_lib')
tiktok_check_lib = _LazyModule('lib.tiktok_check', 'tiktok_check_lib')
script_check_lib = _LazyModule('lib.script_check', 'script_check_lib')
topic_brief_lib = _LazyModule('lib.topic_brief', 'topic_brief_lib')
hook_title_lib = _LazyModule('lib.hook_title', 'hook_title_lib')
reliability_report_lib = _LazyModule('lib.reliability_report', 'reliability_report_lib')
failure_classify_lib = _LazyModule('lib.failure_classify', 'failure_classify_lib')
incident_probe_lib = _LazyModule('lib.incident_probe', 'incident_probe_lib')
id_mask_lib = _LazyModule('lib.id_mask', 'id_mask_lib')
runbook_check_lib = _LazyModule('lib.runbook_check', 'runbook_check_lib')
failure_drill_lib = _LazyModule('lib.failure_drill', 'failure_drill_lib')
keyword_analyze_lib = _LazyModule('lib.keyword_analyze', 'keyword_analyze_lib')
content_optimizer_lib = _LazyModule('lib.content_optimizer', 'content_optimizer_lib')
keyword_generate_lib = _LazyModule('lib.keyword_generate', 'keyword_generate_lib')
micro_niche_lib = _LazyModule('lib.micro_niche', 'micro_niche_lib')
page_analyze_lib = _LazyModule('lib.page_analyze', 'page_analyze_lib')
fresh_keywords_lib = _LazyModule('lib.fresh_keywords', 'fresh_keywords_lib')
topical_authority_lib = _LazyModule('lib.topical_authority', 'topical_authority_lib')

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def _print_translated(prefix, exc, context, lang="ar"):
    """اطبع خطأً مترجمًا للعربية؛ وإن لم تُعرف فئته اطبع الأصل.

    مع lang="en" (الجولة v0.1.41): بادئة الخطأ تُترجم، ورسالة
    «فشلت كل مزودات الذكاء» تُترجم حرفيًا؛ وجسم الخطأ المترجم
    في lib/errors.py يبقى عربيًا (خارج هذه الحزمة)."""
    from lib import errors as errors_lib
    # ج13: فكّ مجموعات الاستثناءات قبل الطباعة — وإلا ظهر
    # «TaskGroup (1 sub-exception)» بلا السبب الحقيقي.
    text = errors_lib.flatten_error_text(exc)
    shown_prefix = i18n_lib.translate_prefix(prefix, lang)
    if i18n_lib.normalize_lang(lang) == "en":
        translated = i18n_lib.translate_llm_all_failed(text, "en")
        if translated != text:
            print("%s: %s" % (shown_prefix, translated))
            return
    if "ماذا حدث:" in text:
        print("%s: %s" % (shown_prefix, text))  # مترجم أصلًا في lib/ — لا تكرر
        return
    explained = errors_lib.explain_error(exc, context)
    if explained["category"] == "unknown":
        print("%s: %s" % (shown_prefix, text))
    else:
        print(errors_lib.format_error(explained))

VERSION = "0.2.1"
# قيد ترخيص الصوت الإنجليزي (الموجة الأولى — W3، مقروء من بطاقة
# الموديل en_US-ryan-medium: CC BY-NC-SA 4.0، انظر docs/voices.md):
# يظهر حرفيًا في نص مساعدة --lang في أوامر run/long-video/
# long-narration/karaoke-ass/quick.
EN_VOICE_LICENSE_NOTE = ("الصوت الإنجليزي للاستخدام الشخصي/التجريبي "
                         "فقط (CC BY-NC-SA 4.0) — لا يُستخدم لفيديوهات "
                         "عملاء مدفوعة")
STUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
# أسرار يوتيوب OAuth تعيش خارج شجرة المستودع (قرار 2026-12-12
# «اعمل الاحسن» بعد تدقيق مستخدم جديد الثاني): مجلد إعداد
# المستخدم القياسي، لا مجلد منشور قد يُرفع بالخطأ. نفس المكان
# في lib/accounts.py (DEFAULT_TOKEN_PATH/DEFAULT_CLIENT_SECRETS_PATH).
SECRETS_DIR = os.path.expanduser("~/.config/qisas-studio")
DEFAULT_CLIENT_SECRETS_PATH = os.path.join(SECRETS_DIR,
                                           "client_secrets.json")
DEFAULT_YOUTUBE_TOKEN_PATH = os.path.join(SECRETS_DIR,
                                          "youtube-token.json")
# سجل مزامنة GitHub المحلي (يكتبه سكربت الرفع في ~/workspace) —
# مصدر سطر «حالة البعيد» في أمر `version` (قراءة محلية فقط،
# بلا شبكة إجبارية).
SYNC_LOG_PATH = os.path.join(os.path.dirname(STUDIO_DIR),
                             "studio.muse-github-snapshot-sync.json")



def cmd_version(as_json=False):
    """اطبع إصدار studio + حالة التحديث بلغة بسيطة (بلا شبكة).

    العرض عبر lib.version_info: سطر إصدار + آخر مزامنة مسجلة
    محليًا بتاريخها (قد لا تكون الأحدث على GitHub) وخطوة
    التحقق — و--json وثيقة منظمة واحدة.
    يرجع 0 دائمًا."""
    from lib import version_info
    state = version_info.read_sync_state(SYNC_LOG_PATH)
    if as_json:
        print(json.dumps(version_info.version_dict(VERSION, state),
                         ensure_ascii=False, allow_nan=False))
        return 0
    print(version_info.format_version(VERSION, state))
    return 0
# الموسيقى الخلفية المدمجة (شوبان — ملكية عامة، assets/music/).
DEFAULT_MUSIC = os.path.join(
    STUDIO_DIR, "assets", "music", "calm-piano-chopin-nocturne-20.mp3")
DEFAULTS = {
    "omniroute": {"base_url": "http://localhost:20128",
                  "model": "ddgw/gpt-5.4-mini",
                  "fallback_model": "groq/openai/gpt-oss-120b",
                  "timeout_seconds": 120,
                  "retries": 1,
                  "retry_delay_seconds": 5},
    "openmontage": {"root": "~/workspace/openmontage",
                    "projects_dir": "~/workspace/openmontage/projects"},
    "concat": {"bin": "~/workspace/concat/squashfs-root/usr/bin/concat",
               "projects_dir": "~/workspace/concat/projects"},
    # headless/openreel أدوات خاصة بالمالك خارج المستودع — بلا
    # مسار افتراضي (None): من يضبطها في config.yaml تعمل له،
    # ومن لا يضبطها يرفع الاستخدام خطأً بدل مسار ميت؛ والبديل
    # `--backend mlt` أو `concat` (جولة v0.1.68).
    "headless": {"root": None, "editor": None},
    "openreel": {"root": None, "render": None},
    "video": {"width": 720, "height": 1280, "fps": 30,
              "codec": "h264", "crf": 20, "image_clip_seconds": 5,
              # المظهر الموحد المعتمد 2026-12-18 «احسن»:
              # درجة Match Look على كل فيديو إنتاج افتراضيًا؛
              # إيقافه grade: null أو --grade none.
              "grade": "match"},
    "paths": {"workspace": "~/workspace",
              "videos_dir": "~/workspace/videos",
              # ج5 — 2026-12-07: مسارات مشتقة من جذر النسخة
              # (STUDIO_DIR) لا مثبتة على ~/workspace/studio —
              # فنسخة في أي مكان تكتب تشغيلاتها داخل نفسها،
              # وتطابق تخطيط المالك دون تثبيت مساره.
              "runs_dir": os.path.join(STUDIO_DIR, "runs"),
              # بلا ملف طابور افتراضي: المثال يقول اتركه فارغًا،
              # و`queue add` ينشئ الطابور عند أول قصة.
              "queue_file": ""},
    "publish": {"page_id": "",
                "youtube_client_secrets":
                    DEFAULT_CLIENT_SECRETS_PATH,
                "youtube_token": DEFAULT_YOUTUBE_TOKEN_PATH,
                "youtube_privacy": "public",
                # بلا قناة افتراضية (ج5): كانت معرّف قناة المالك،
                # فيحلّل `analyze` قناته بصمت؛ والفراغ يرجع
                # «معرّف قناة يوتيوب غير مضبوط» صراحةً.
                "youtube_channel_id": ""},
    "long_video": {"default_music": ""},
    # لوحة الأرقام (metrics-board/perf-memory feed/recycle):
    # بلا افتراضيات مالك — فارغ = «غير مضبوط» صراحة.
    "metrics": {"youtube_channel": "", "facebook_page_id": "",
                "tiktok_daily_dir": "", "tiktok_username": ""},
    "schedule": {"morning": "09:00", "evening": "20:30"},
    "narration": {"voice": "piper"},
    # رصيد Veo مسجَّل يدويًا (ليس حيًا من API — لا واجهة رسمية
    # لرصيد Flow): يُحدَّث بعد كل توليد في Flow؛ والافتراضي
    # «غير مضبوط» (None) لا رقمًا. التكلفة اليومية بسقف Veo
    # Lite المعتمد 2026-12-13: 10/كليب حتى 50/يوم (لا 100–140
    # القديمة). (ن4 — 2026-12-01: بلا أرقام مالك كافتراضي.)
    "veo": {"balance_units": None, "renews": None,
            "daily_cost_min": 10, "daily_cost_max": 50},
    # هوك وكابشن اليوم عبر studio-ai (2026-12-14): مفعَّل في
    # خط الإنتاج اليومي (daily --execute) بسياق القناة وكاش
    # يوم وحد جودة 65، وfallback يدوي آمن عند فشل النموذج.
    # الوضع التجريبي لا ينفق إلا بـ`daily --ai` صريح،
    # و`--no-ai` أو enabled: false يوقفانه.
    "daily_ai": {"enabled": True, "min_score": 65,
                 "use_cache": True, "cache_ttl": 86400,
                 "use_context": True},
}


# قصص الطابور التي لها مشروع OpenMontage جاهز، برقمها في ملف
# الطابور: رقم القصة → (slug القصة في studio، اسم مشروع OpenMontage).
# أي قصة خارج هذه الخريطة بلا مشروع مُعدّ فتُتخطى في run-queue
# (لا يُخترع سيناريو من لا شيء). تُحدَّث الخريطة كلما جُهّز مشروع
# جديد لقصة من الطابور.
KNOWN_PROJECTS = {
    4: ("anza", "anza-part1"),  # العنزة المباركة
}


def load_config():
    # تجاوز مسار الإعداد من البيئة (STUDIO_CONFIG) — للاختبارات
    # وللتشغيل بإعداد مخصص بلا لمس config.yaml الافتراضي؛ بلا
    # المتغير يُستخدم config.yaml بجانب studio.py كما قبل.
    # (عيب CI #363: سلوك يعتمد على config.yaml الخاص بالمالك
    # لا يمكن اختباره في نسخة جديدة بلا هذا التجاوز.)
    cfg = json.loads(json.dumps(DEFAULTS, allow_nan=False))  # نسخة عميقة
    here = os.path.dirname(os.path.abspath(__file__))
    override = os.environ.get("STUDIO_CONFIG")
    if override:
        candidates = [os.path.expanduser(override)]
    else:
        candidates = [os.path.join(here, name)
                      for name in ("config.yaml", "config.yml")]
    for path in candidates:
        if not os.path.isfile(path):
            if override:
                print("تحذير: ملف الإعداد STUDIO_CONFIG غير موجود: %s — "
                      "يُستخدم الافتراضي" % path, file=sys.stderr)
            continue
        try:
            import yaml
            with open(path, encoding="utf-8") as f:
                user = yaml.safe_load(f) or {}
            _deep_update(cfg, user)
        except ImportError:
            print("تحذير: PyYAML غير متاح — يُستخدم الإعداد الافتراضي",
                  file=sys.stderr)
        except Exception as e:
            print("تحذير: تعذر قراءة %s (%s) — يُستخدم الافتراضي"
                  % (path, e), file=sys.stderr)
        break
    # تحقق: أي قسم أُبدل بنوع خاطئ (مثلًا نص بدل قاموس) يُعاد للافتراضي
    for section, default in DEFAULTS.items():
        if not isinstance(cfg.get(section), dict):
            print("تحذير: قسم %s في الإعداد بنوع خاطئ — يُستخدم الافتراضي"
                  % section, file=sys.stderr)
            cfg[section] = json.loads(json.dumps(default, allow_nan=False))
    return cfg


def _deep_update(base, user):
    for k, v in user.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_update(base[k], v)
        else:
            base[k] = v


def parse_size(text):
    """فسّر مقاس فيديو بصيغة WxH (مثال: 1280x720) إلى (عرض، ارتفاع).

    يُستخدم مع --size في run/assemble للفيديو الأفقي (الفيديو الطويل
    الأسبوعي). يرفع ValueError برسالة عربية عند أي صيغة غير صالحة.
    """
    if not isinstance(text, str):
        raise ValueError("المقاس يجب أن يكون نصًا بصيغة WxH مثل 1280x720")
    parts = text.strip().lower().split("x")
    if len(parts) != 2:
        raise ValueError("المقاس بصيغة WxH مثل 1280x720 (وصل: %s)" % text)
    try:
        width = int(parts[0])
        height = int(parts[1])
    except ValueError:
        raise ValueError("المقاس بصيغة WxH بأرقام صحيحة (وصل: %s)" % text)
    if width <= 0 or height <= 0:
        raise ValueError("أبعاد المقاس يجب أن تكون موجبة (وصل: %s)" % text)
    from lib.paths import check_size
    return check_size(width, height, "المقاس")


def expand(p):
    return os.path.expanduser(os.path.expandvars(str(p)))


def validate_run_component(name, what="اسم القصة"):
    r"""تحقق من مكوّن مسار واحد (slug قصة أو معرّف تشغيل) قبل ضمّه إلى مسار.

    يرفض أي قيمة قد تخرج بالمسار من مجلد التشغيل: فواصل مسارات (`/` أو
    `\`)، أو `..`، أو حرف NUL، أو البدء بنقطة أو بشرطة (حقن أعلام).
    القيم الصالحة مثل: anza، aisha-part2، test_1.
    """
    from lib.paths import safe_component
    return safe_component(name, what)


def run_dir_for(runs_dir, run_id):
    """مسار تشغيل داخل runs_dir مع تحقق دفاعي بعد الـresolve.

    يتحقق أولًا من مكوّن المسار، ثم يتأكد بعد حلّ المسار المطلق أن
    الناتج ما زال داخل runs_dir (دفاع بالعمق ضد `..` والروابط الرمزية).
    """
    validate_run_component(run_id, "معرّف التشغيل")
    base = Path(os.path.realpath(runs_dir))
    target = Path(os.path.realpath(os.path.join(str(base), run_id)))
    if not target.is_relative_to(base):
        raise ValueError("معرّف التشغيل يخرج عن مجلد التشغيل: %s" % run_id)
    return str(target)


def new_run(runs_dir, story):
    validate_run_component(story, "اسم القصة")
    ts = time.strftime("%Y%m%d-%H%M%S")
    run_id = "%s-%s" % (story, ts)
    run_dir = run_dir_for(runs_dir, run_id)
    # إصلاح اختبار اختراق 2026-11-22 (L14): الفحص ثم الإنشاء
    # (exists + makedirs exist_ok=True) كان سباقًا نظريًا —
    # تشغيلان متوازيان في نفس الثانية قد يأخذا نفس المجلد.
    # الآن إنشاء ذري: makedirs(..., exist_ok=False) والتعارض
    # (FileExistsError) يعيد المحاولة بلاحقة رقمية.
    n = 2
    for _attempt in range(10000):
        try:
            os.makedirs(run_dir, exist_ok=False)
            return run_id, run_dir
        except FileExistsError:
            run_id = "%s-%s-%d" % (story, ts, n)
            run_dir = run_dir_for(runs_dir, run_id)
            n += 1
    raise OSError("تعذّر إنشاء مجلد تشغيل فريد بعد 10000 محاولة: %s"
                  % story)


def write_log(run_dir, log):
    with open(os.path.join(run_dir, "run-log.json"), "w",
              encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2, allow_nan=False)


# ---------------------------------------------------------------- status
def _omniroute_bind_address(port=20128, lang="ar"):
    """عنوان ربط خادم OmniRoute من /proc/net/tcp.

    يقرأ المنفذ 20128 ويعيد عنوان الاستماع الفعلي؛ تحذير صريح
    إن لم يكن loopback (اختبار اختراق 2026-11-21: الخادم كان
    يربط 0.0.0.0 لأن المتغير الصحيح HOSTNAME لا
    OMNIROUTE_SERVER_HOST).
    """
    try:
        with open("/proc/net/tcp", encoding="utf-8") as f:
            for line in f:
                parts = line.split()
                if len(parts) < 4:
                    continue
                try:
                    local = parts[1]
                    addr, p = local.rsplit(":", 1)
                    port_no = int(p, 16)
                except ValueError:
                    continue
                if port_no != port or parts[3] != "0A":
                    continue
                ip = ".".join(str(int(addr[i:i + 2], 16))
                              for i in (6, 4, 2, 0))
                if ip == "127.0.0.1":
                    return i18n_lib.t("status_loopback", lang)
                return i18n_lib.t("status_bind_warn", lang, ip)
    except OSError:
        pass
    return i18n_lib.t("status_bind_unknown", lang)


def _cmd_status_body(cfg, lang="ar"):
    ok = True
    print(i18n_lib.t("status_llm_section", lang))
    base = cfg["omniroute"]["base_url"]
    try:
        req = urllib.request.Request(base.rstrip("/") + "/")
        with urllib.request.urlopen(req, timeout=8) as resp:
            print(i18n_lib.t("status_server_up", lang, base, resp.status))
    except Exception as e:
        print(i18n_lib.t("status_server_down", lang, base, e))
        ok = False
    print(i18n_lib.t("status_bind", lang,
                      _omniroute_bind_address(lang=lang)))
    try:
        out = subprocess.run(["omniroute", "providers", "list"],
                             capture_output=True, text=True, errors="replace", timeout=30)
        from lib import status_ar
        rows = status_ar.clean_provider_rows(out.stdout)
        if lang == "en":
            print(i18n_lib.t("status_providers", lang,
                             ("; ".join(rows) if rows
                              else i18n_lib.t("status_no_providers",
                                              lang))))
        else:
            print(status_ar.providers_line(rows))
    except Exception as e:
        print(i18n_lib.t("status_providers_error", lang, e))
    print(i18n_lib.t("status_openmontage", lang))
    from lib import status_ar as _status_ar
    root = expand(cfg["openmontage"]["root"])
    print("  %s: %s" % (_status_ar.short_path(root), i18n_lib.t(
        "status_exists" if os.path.isdir(root) else "status_missing",
        lang)))
    print(i18n_lib.t("status_concat", lang))
    b = expand(cfg["concat"]["bin"])
    print("  %s: %s" % (_status_ar.short_path(b), i18n_lib.t(
        "status_exists" if os.path.isfile(b) else "status_missing",
        lang)))
    print(i18n_lib.t("status_headless", lang))
    h = expand(cfg["headless"]["editor"])
    print("  %s: %s" % (_status_ar.short_path(h), i18n_lib.t(
        "status_exists" if os.path.isfile(h) else "status_missing",
        lang)))
    print(i18n_lib.t("status_mlt", lang))
    print("  %s" % (i18n_lib.t("status_available", lang)
                     if shutil_which("melt")
                     else i18n_lib.t("status_melt_missing", lang)))
    print(i18n_lib.t("status_ffmpeg", lang))
    print("  %s" % (i18n_lib.t("status_available", lang)
                     if shutil_which("ffmpeg")
                     else i18n_lib.t("status_unavailable", lang)))
    print(i18n_lib.t("status_memory", lang))
    free, total = _status_ar.read_memory_mb()
    if lang == "en":
        if free is not None:
            print(i18n_lib.t("status_memory_free", lang, free))
    else:
        print(_status_ar.memory_line(free, total))
    # الذاكرة كما قُرئت هنا تُمرَّر للحكم — قراءة واحدة، فلا
    # يقول الحكم «جاهز ✅» وسطر الذاكرة «الريندر قد يفشل».
    return (0 if ok else 1), free


def cmd_status(cfg, lang="ar", as_json=False):
    """حالة الطبقات بسطر حكم أول: «جاهز» أو «جاهز مع تحذير» أو
    «غير جاهز للريندر» (ذاكرة حرجة) أو «ينقصك كذا» بأسماء
    النواقص — و--json العالمي وثيقة واحدة فعلًا لا تجاهل صامت.
    ok تعني الطبقات موجودة وترد؛ تحذير الذاكرة في warnings
    والحكم نفسه، ولا يغيّر رمز الخروج (تحذير لا عطل طبقة)."""
    import contextlib
    import io
    from lib import status_ar as _status_ar
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc, free_mb = _cmd_status_body(cfg, lang=lang)
    lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
    markers = ("غير موجود", "غير متاح", "لا يرد", "missing",
               "not available", "not responding")
    missing = [ln.strip() for ln in lines
               if any(m in ln for m in markers)]
    if rc != 0 and not missing:
        missing = ["راجع الأسطر التالية"]
    verdict, warnings = _status_ar.verdict_line(missing, free_mb)
    ok = rc == 0 and not missing
    if as_json:
        print(json.dumps({"ok": ok, "verdict": verdict,
                          "missing": missing, "warnings": warnings,
                          "lines": lines},
                         ensure_ascii=False, allow_nan=False))
    else:
        print(verdict)
        for ln in lines:
            print(ln)
    return rc


# أدوات يتوقع خط الإنتاج وجودها في PATH (روابط /usr/local/bin
# لنسخها في الـhome). إن غاب أحدها أو غاب ملف خدمة systemd، يُشغَّل
# سكربت الاستعادة تلقائيًا — إصلاح ذاتي بعد أي مسح كامل.
# (fc-list: أُضيف 2026-11-22 — fontconfig حزمة apt تُمسح مع الريستارت
# وكان فحص الخطوط بلا تغطية إصلاح.)
_EXPECTED_TOOLS = ("ffmpeg", "melt", "yt-dlp", "omniroute", "ollama",
                   "piper", "zstd", "fc-list")
_SETUP_ENV_SCRIPT = os.path.join(os.path.expanduser("~"), "workspace",
                                  "setup-env.sh")
_UNIT_FILE = "/etc/systemd/system/studio-env-restore.service"
# أدوات الحماية وقاعدة ClamAV — تعيش في الـhome (جولة v0.1.65)
# وتُمسح مع كل ريستارت، وحارس البيئة ensure-env.sh يعيدها في
# الخلفية (انظر _ensure_protection_tools). الفحص هنا على مسارات
# الـhome نفسها لا على أسماء apt في PATH ولا على /var/lib/clamav
# (غير موجود على هذه الآلة أصلًا) — وإلا ظهر تحذير كاذب عن قاعدة
# موجودة فعلًا (ع14).
_PROTECTION_TOOLS = ("lynis", "clamscan", "rkhunter", "chkrootkit",
                     "fail2ban-client", "ufw")
# مسارات أدوات الحماية في الـhome — مطابقة لخريطة protect_tool_path
# في ensure-env.sh (lynis شجرة في protection/bin/lynis؛ والباقي
# ثنائيات/أغلفة في ~/opt/*). lynis يُفحص حضورًا قابلًا للتنفيذ
# (-x) فقط: لا يعمل إلا من داخل مجلده فيرفض --version من خارجه.
_PROTECTION_TOOL_PATHS = {
    "lynis": "~/workspace/protection/bin/lynis/lynis",
    "clamscan": "~/opt/clamav/usr/bin/clamscan",
    "rkhunter": "~/opt/rkhunter/bin/rkhunter",
    "chkrootkit": "~/opt/chkrootkit/usr/sbin/chkrootkit",
    "fail2ban-client": "~/opt/fail2ban/bin/fail2ban-client",
    "ufw": "~/opt/ufw/bin/ufw",
}


def _protection_tool_present(tool):
    """هل أداة الحماية موجودة وقابلة للتنفيذ؟ مسار الـhome أولًا،
    وshutil.which احتياطيًا (نسخة apt على PATH إن وُجدت)."""
    import shutil
    path = os.path.expanduser(_PROTECTION_TOOL_PATHS[tool])
    if os.path.isfile(path) and os.access(path, os.X_OK):
        return True
    return shutil.which(tool) is not None


def _resolve_ensure_env_script():
    """مسار سكربت حارس البيئة: نسخة المستودع أولًا (تعمل على أي
    جهاز يُستنسخ إليه المشروع)، واحتياطيًا نسخة ~/workspace/
    على جهاز المالك (ع14 — البند 3)."""
    repo_script = Path(__file__).resolve().parent / "ensure-env.sh"
    if repo_script.is_file():
        return str(repo_script)
    return os.path.join(os.path.expanduser("~"), "workspace",
                        "ensure-env.sh")


_ENSURE_ENV_SCRIPT = _resolve_ensure_env_script()
# قاعدة ClamAV في الـhome (~/opt/clamav/db) لا /var/lib/clamav
# (مسار apt — غير موجود على هذه الآلة؛ فحصه كان يبلغ القاعدة
# غائبة دائمًا حتى بعد الاستعادة — ع14 البند 1). الفحص في
# _ensure_protection_tools يطابق ملفات *.cvd/*.cld داخل هذا المجلد.
_CLAMAV_DB_DIR = os.path.join(os.path.expanduser("~"), "opt", "clamav",
                              "db")


def _script_safe_to_run(script):
    """هل سكربت الاستعادة آمن للتشغيل التلقائي؟

    سكربتات الاستعادة تُنفَّذ تلقائيًا بصلاحيات المستخدم، فأي عبث
    بها يتحول إلى تنفيذ كود. ارفض التشغيل إن لم يكن السكربت ملفًا
    عاديًا مملوكًا للمستخدم (أو root) أو كان قابلًا للكتابة من
    الجميع. (إصلاح اختبار اختراق 2026-11-21.)
    """
    try:
        st = os.stat(script)
    except OSError:
        return False
    import stat as _stat
    if not _stat.S_ISREG(st.st_mode):
        return False
    if st.st_uid not in (os.getuid(), 0):
        return False
    if st.st_mode & 0o002:
        return False
    return True


def _log_auto_script(script, reason):
    """سجّل كل تشغيل تلقائي لسكربت استعادة (بدل إخفائه في DEVNULL)."""
    try:
        log = os.path.join(os.path.expanduser("~"), "workspace", "studio",
                           "runs", "ensure-env-runs.log")
        os.makedirs(os.path.dirname(log), exist_ok=True)
        with open(log, "a", encoding="utf-8") as f:
            f.write("%s تشغيل تلقائي: %s (%s)\n"
                    % (time.strftime("%Y-%m-%dT%H:%M:%S"), script, reason))
    except OSError:
        pass


# أوامر الموجة ب (جولة v0.1.63) لا تحتاج استعادة البيئة ولا خادم
# OmniRoute: أغلفة قراءة/إعداد خفيفة فوق وحدات lib/ — فتُعامل
# كأوامر قراءة فقط هنا (تحذير فقط عند غياب أداة، بلا استرداد
# متزامن وبلا تشغيل خادم).
_NEW_COMMANDS = ("approval", "team", "routines", "check-back", "usage",
                 "models", "round-pack", "handoffs", "keys", "sentinel",
                 "control", "inspect", "read-log", "search-log",
                 "send-work", "wait-job", "interrupt-job", "switch-model",
                 "wait", "events", "brief", "workers", "export",
                 "features", "triage", "recipe", "webhook", "setup",
                 "router", "clip-rank", "round-state",
                 "caption-templates",
                 # أوامر قراءة فقط من الأدوات الداخلية الصغيرة
                 # (جولة أنماط v0.1.68): بلا استرداد بيئة وبلا خادم.
                 "check-job", "show-latest", "rank-ideas")
_READONLY_COMMANDS = ("today", "version", "schema", "settings",
                     "trend-watch", "compress-output", "yt-research",
                     "metrics-board",
                     "tools-compact", "context-store",
                     "agent-ui", "mcp-kit",
                     "voice-clone", "local-ai", "music-gen", "video-breakdown", "parity-ledger", "transcript-edit", "fleet", "checkin-plan",
                     "case-router",
                     "dilemma-votes", "scene-style",
                     "recycle") + _NEW_COMMANDS


def _is_readonly_invocation(args):
    """هل هذا الاستدعاء قراءة فقط فلا يطلق استرداد بيئة؟

    أوامر مختلطة (caption-qc/notify-outbox) قراءتها افتراضية
    وكتابتها بعلم/أمر فرعي صريح — فالفحص على الاستدعاء نفسه
    لا اسم الأمر وحده (تدقيق مستخدم جديد 12 ديسمبر: فحص
    كابشن بسيط كان يطلق استعادة 300 ثانية لغياب melt).
    """
    if args.cmd in _READONLY_COMMANDS:
        return True
    if args.cmd == "caption-edit":
        # بلا --out تحويل/فحص في الذاكرة فقط؛ الكتابة بعلم صريح
        # إلى ملف جديد (الأصل لا يُمس أبدًا).
        return not getattr(args, "out", None)
    if args.cmd == "caption-qc":
        return not (getattr(args, "quarantine", False)
                    or getattr(args, "fix_out", None)
                    or getattr(args, "translate_out", None))
    if args.cmd == "perf-memory":
        return getattr(args, "perf_cmd", None) not in (
            "record", "feed")
    if args.cmd == "prompt-bank":
        return getattr(args, "prompt_bank_cmd", None) in (
            "list", "search", "check", "stats", "export",
            "recent")
    if args.cmd == "growth-kit":
        return getattr(args, "growth_cmd", None) in (
            "proposals", "series-show", "slot-plan",
            "pronounce-check", "retention-link", "viral-alert",
            "funnel", "question-bank")
    if args.cmd == "notify-outbox":
        return getattr(args, "outbox_cmd", None) in ("list", "dead")
    if args.cmd == "puppet":
        return getattr(args, "puppet_cmd", None) == "poses"
    if args.cmd == "stage-gate":
        return getattr(args, "gate_cmd", None) == "status"
    if args.cmd == "board":
        return getattr(args, "action", None) in (
            "list", "show", "artifacts", "read-artifact", "watchdog")
    if args.cmd == "run-policy":
        return getattr(args, "action", None) in (
            "attendance", "exit-code", "retry", "trust-check",
            "url-check", "turn-summary") or (
            getattr(args, "action", None) == "autonomy"
            and not (getattr(args, "approved", False)
                     or getattr(args, "denied", False)))
    if args.cmd == "governance":
        return getattr(args, "action", None) in (
            "policy-check", "access-list", "spend-report",
            "audit-export", "retention-plan", "ai-label-verify",
            "skill-proposals")
    if args.cmd == "flow-graph":
        return getattr(args, "action", None) in ("validate", "history")
    if args.cmd == "boundary":
        return True  # فحص/محاكاة فقط — لا كتابة
    if args.cmd == "routine-guard":
        return getattr(args, "action", None) == "list"
    if args.cmd == "credit-ledger":
        return getattr(args, "action", None) == "report"
    if args.cmd == "goal-loop":
        return getattr(args, "action", None) in ("verdict", "show")
    if args.cmd == "reach-kit":
        return True  # مسبار/خطة محلية قراءة فقط
    if args.cmd == "html-frame":
        return True  # مواصفة/معاينة/خطة محلية قراءة فقط
    if args.cmd == "visual-plan":
        return True  # خطة/بوابات محلية قراءة فقط بلا رندر
    if args.cmd == "remake-kit":
        return getattr(args, "action", None) != "project" or not getattr(args, "out", "")
    if args.cmd == "take-kit":
        return True  # خطة/فحص محلي قراءة فقط
    if args.cmd in ("pipeline-kit", "defense-kit", "foss-kit",
                    "saas-kit", "opencode-kit", "llmfit-kit",
                    "rscode-kit"):
        return True  # خطة/تدقيق محلي قراءة فقط
    if args.cmd == "research-kit":
        return getattr(args, "action", None) in (
            "plan", "verify", "show", "social-plan")
    if args.cmd == "web-design-kit":
        return True  # تدقيق/استخراج محلي قراءة فقط
    if args.cmd == "persona-video-kit":
        return getattr(args, "action", None) in ("prompts", "show")
    if args.cmd == "teach":
        return getattr(args, "action", None) in (
            "show", "list", "handover-status", "guard")
    if args.cmd == "approval":
        sub = getattr(args, "approval_cmd", None)
        if sub == "show":
            return True
        if sub == "guidance":
            return getattr(args, "text", None) is None
        if sub == "breaker":
            return getattr(args, "breaker_cmd", "status") == "status"
        if sub == "parked":
            return getattr(args, "parked_cmd", None) in (None, "list")
    return False
# "schema" قراءة فقط: يبني المحلل ويطبع JSON — بلا استرداد بيئة
# ولا فحص أدوات حماية ولا تشغيل خادم؛ وإلا كسر تحذير البيئة
# في حاوية نظيفة JSONَ المخطط (عيب CI #363 على v0.1.69).


_EXPECTED_LINKS = {
    "melt": "~/opt/mlt/bin/melt",
    "yt-dlp": "~/.local/bin/yt-dlp",
    "omniroute": "~/.npm-global/bin/omniroute",
    "ollama": "~/opt/ollama/bin/ollama",
    "piper": "~/.local/bin/piper",
    "zstd": "~/.local/bin/zstd",
    "clamscan": "~/opt/clamav/usr/bin/clamscan",
}
_EXPECTED_PATH_LINKS = {
    "/var/lib/clamav": "~/opt/clamav/db",
    "/etc/clamav/certs": "~/opt/clamav/etc/clamav/certs",
}


def _fast_restore_links():
    """استعادة فورية للروابط الممسوحة عند أول طلب (حل دائم 2026-12-15).

    ريستارت VM يمسح روابط /usr/local/bin ومسارات ClamAV وملف
    الخدمة بالتصميم ولا يمكن منع المسح على هذه المنصة؛ فالحل
    استعادة ذاتية في أقل من ثانية عند بدء أي أمر — حتى أوامر
    القراءة فقط التي كانت تتخطى الاسترداد كليًا فتفشل أدواتها.
    الفحص رخيص (readlink) ولا يُستدعى الحارس إلا عند غياب فعلي،
    ووضع --fast يعيد الخدمة والروابط والمسارات فقط بلا خادم
    ولا إصلاح خلفي. best-effort: أي فشل تحذير فقط.
    """
    missing = not os.path.isfile(_UNIT_FILE)
    for tool, target in _EXPECTED_LINKS.items():
        link = os.path.join("/usr/local/bin", tool)
        try:
            if os.readlink(link) != os.path.expanduser(target):
                # melt قد يشير لنسخة apt بديلًا مقبولًا
                if not (tool == "melt"
                        and os.readlink(link) == "/usr/bin/melt"):
                    missing = True
                    break
        except OSError:
            missing = True
            break
    if not missing:
        for link, target in _EXPECTED_PATH_LINKS.items():
            try:
                if os.readlink(link) == os.path.expanduser(target):
                    continue
            except OSError:
                pass
            # مجلد شهادات حقيقي فيه clamav.crt مقبول بلا رابط
            if link == "/etc/clamav/certs" and os.path.isfile(
                    os.path.join(link, "clamav.crt")):
                continue
            missing = True
            break
    if not missing:
        return
    script = _ENSURE_ENV_SCRIPT
    if not os.path.isfile(script) or not _script_safe_to_run(script):
        print("تحذير: روابط بيئة ممسوحة ولا حارس آمن لاستعادتها",
              file=sys.stderr)
        return
    _log_auto_script(script, "استعادة فورية للروابط (--fast)")
    try:
        subprocess.run(["/bin/bash", script, "--fast"], timeout=30,
                       stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)
    except (OSError, subprocess.TimeoutExpired) as e:
        print("تحذير: فشلت الاستعادة الفورية للروابط (%s)" % e,
              file=sys.stderr)


def _ensure_environment(read_only=False):
    """أصلح البيئة بنفسك قبل حلّ الأدوات (best-effort، بلا فشل).

    يضيف مجلدي أدوات الـhome إلى PATH أولًا (شل التنفيذ لا يشملهما
    أصلًا)، فإن بقيت أداة متوقعة غائبة أو غاب ملف الخدمة، يشغّل
    setup-env.sh مرة واحدة بمهلة 300 ثانية. وأخيرًا يتأكد أن خادم
    OmniRoute شغال على loopback لأن أمر `chat` يحتاجه (عيب 2026-11-21).
    أي فشل يُسجَّل تحذيرًا فقط ولا يوقف التشغيل. حارس البيئة
    STUDIO_ENV_RESTORED يمنع إعادة تشغيل سكربت الاستعادة في
    الاستدعاءات المتداخلة؛ أما فحص الخادم فرخيص فيُعاد كل مرة.

    إصلاح بطء بدء التشغيل 2026-11-26 (عيب: `version` استغرق
    323 ثانية): غياب ملف الخدمة وحده كان يطلق الاستعادة المتزامنة
    بمهلة 300 ثانية حتى مع وجود كل الأدوات — فصار يُطلقها في
    الخلفية (Popen) بلا حظر، لأن خطوة 0 من setup-env.sh تعيد
    الملف من نسخة الـhome في ثوانٍ. أما أمر قراءة فقط
    (`read_only=True`، مثل `version`) فلا يطلق أي استرداد إطلاقًا
    ولا فحص أدوات الحماية ولا خادم OmniRoute — تحذير على stderr
    فقط. والأداة الغائبة فعلًا في أمر إنتاجي ما زالت تطلق
    الاسترداد المتزامن كما هو (مهلة 300 ثانية معلنة في التحذير).
    """
    import shutil
    home = os.path.expanduser("~")
    # مجلدات أدوات الـhome كلها على PATH (حل دائم 2026-12-15):
    # melt/ollama/clamscan تعيش في ~/opt فتنجو من مسح روابط
    # /usr/local/bin مع الريستارت — بلا هذا الاعتماد على الرابط
    # كان أول أمر بعد الريستارت يراها غائبة رغم وجودها منزليًا.
    for d in (os.path.join(home, ".local", "bin"),
              os.path.join(home, ".npm-global", "bin"),
              os.path.join(home, "opt", "mlt", "bin"),
              os.path.join(home, "opt", "ollama", "bin"),
              os.path.join(home, "opt", "clamav", "usr", "bin")):
        if os.path.isdir(d) and d not in os.environ.get("PATH", ""):
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")
    _restored = os.environ.get("STUDIO_ENV_RESTORED") == "1"
    if not _restored:
        _fast_restore_links()
    if not _restored:
        missing = [t for t in _EXPECTED_TOOLS if shutil.which(t) is None]
        # مكتبتا بايثون النظاميتان (PyYAML/Pillow) — حزمتا apt قد تُمسحان
        # مع الريستارت ولا يغطيهما `command -v`؛ فحص الاستيراد يطلق
        # الاستعادة نفسها (setup-env.sh يعيد تثبيتهما في الخطوة 8).
        # إصلاح 2026-11-22 (حل مشكلة التثبيت بعد إعادة التشغيل).
        import importlib.util as _ilu
        py_missing = [m for m in ("yaml", "PIL")
                      if _ilu.find_spec(m) is None]
        if py_missing:
            missing = missing + ["python:%s" % m for m in py_missing]
        unit_missing = not os.path.isfile(_UNIT_FILE)
        if missing or unit_missing:
            script = _SETUP_ENV_SCRIPT
            if not os.path.isfile(script):
                # إلى stderr لا stdout — فمخرجات JSON للأوامر
                # (مثل avatar-job --template وcheck --json) تبقى
                # قابلة للقراءة الآلية في بيئة متدهورة.
                print("تحذير: أدوات غائبة (%s) ولا يوجد سكربت استعادة %s"
                      % (", ".join(missing) or "ملف الخدمة", script),
                      file=sys.stderr)
            else:
                reasons = []
                if missing:
                    reasons.append("أدوات غائبة (%s)" % ", ".join(missing))
                if unit_missing:
                    reasons.append("ملف الخدمة غائب")
                reason_text = " و".join(reasons)
                if read_only:
                    # أمر قراءة فقط: تحذير فقط، بلا أي استرداد
                    # (لا متزامن ولا خلفي) وبلا فحص حماية/خادم.
                    print("تحذير: %s — أمر قراءة فقط، لا استرداد"
                          % reason_text, file=sys.stderr)
                elif missing:
                    print("تحذير: %s — تشغيل سكربت الاستعادة… "
                          "(قد يستغرق حتى 300 ثانية)"
                          % reason_text, file=sys.stderr)
                    if not _script_safe_to_run(script):
                        print("تحذير: سكربت الاستعادة غير آمن للتشغيل "
                              "التلقائي (مالك/صلاحيات) — يُتخطى: %s"
                              % script, file=sys.stderr)
                    else:
                        _log_auto_script(script, reason_text)
                        env = dict(os.environ)
                        env["STUDIO_ENV_RESTORED"] = "1"
                        try:
                            subprocess.run(["/bin/bash", script], env=env,
                                           timeout=300,
                                           stdout=subprocess.DEVNULL,
                                           stderr=subprocess.DEVNULL,
                                           check=False)
                        except (OSError,
                                subprocess.TimeoutExpired) as e:
                            print("تحذير: فشلت استعادة البيئة تلقائيًا "
                                  "(%s) — أكمل بدونها" % e, file=sys.stderr)
                else:
                    # غياب ملف الخدمة وحده: الاستعادة في الخلفية
                    # بلا حظر — خطوة 0 من السكربت تعيد الملف
                    # من نسخة الـhome في ثوانٍ (نفس نمط
                    # _ensure_protection_tools).
                    print("تحذير: %s — تشغيل سكربت الاستعادة في الخلفية…"
                          % reason_text, file=sys.stderr)
                    if not _script_safe_to_run(script):
                        print("تحذير: سكربت الاستعادة غير آمن للتشغيل "
                              "التلقائي (مالك/صلاحيات) — يُتخطى: %s"
                              % script, file=sys.stderr)
                    else:
                        _log_auto_script(script, reason_text)
                        env = dict(os.environ)
                        env["STUDIO_ENV_RESTORED"] = "1"
                        try:
                            subprocess.Popen(
                                ["/bin/bash", script], env=env,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                                stdin=subprocess.DEVNULL,
                                start_new_session=True,
                                close_fds=True)
                        except OSError:
                            pass
    if read_only or _restored:
        # STUDIO_ENV_RESTORED=1 (اختبارات/استدعاء متداخل): لا
        # إصلاح خلفي ولا إقلاع خادم — كان يطلق ensure-env في CI.
        return
    _ensure_protection_tools()
    _ensure_omniroute_server()


_OMNIROUTE_URL = "http://127.0.0.1:20128"


def _omniroute_server_up(timeout=2):
    """هل خادم OmniRoute يرد على /api/health؟ (أي حالة دون 500 تعني شغالًا)."""
    try:
        with urllib.request.urlopen(_OMNIROUTE_URL + "/api/health",
                                    timeout=timeout) as resp:
            return 200 <= resp.status < 500
    except Exception:
        return False


def _ensure_omniroute_server():
    """تأكد أن خادم OmniRoute شغال على loopback قبل أي استدعاء ذكاء.

    عيب وُجد في اختبار النظام 2026-11-21: أمر `omniroute chat` ليس
    مستقلًا — هو عميل HTTP للخادم على localhost:20128؛ وإن كان الخادم
    متوقفًا يفشل بصمت (exit 1 بلا أي رسالة خطأ، لأن ApiError يحمل
    exitCode فيُنهي العملية دون طباعة)، فيظن studio أن النماذج
    المجانية معطلة بينما المشكلة أن الخادم متوقف فقط. تحذير فحص
    التحديثات على stderr ضجيج غير قاتل ويُحذف من المخرجات أصلًا.
    خادم OmniRoute شغال على 127.0.0.1 فقط (HOSTNAME) فلا
    ينكشف على الشبكة، ويبقى شغالًا — أمر chat يحتاجه في كل تشغيل.
    تنبيه (اختبار اختراق 2026-11-21): الخادم يقرأ `HOSTNAME`
    لا `OMNIROUTE_SERVER_HOST` (server.js: `HOSTNAME || '0.0.0.0'`)،
    فالمتغير القديم وحده كان يترك الخادم على كل الواجهات.
    best-effort: أي فشل تحذير فقط ولا يوقف التشغيل.
    """
    import shutil
    if _omniroute_server_up():
        return
    if shutil.which("omniroute") is None:
        return
    env = dict(os.environ)
    env["HOSTNAME"] = "127.0.0.1"
    env["OMNIROUTE_SERVER_HOST"] = "127.0.0.1"
    # إصلاح 2026-11-21 (اختبار اختراق): REQUIRE_API_KEY=true إلزامي —
    # افتراضي حزمة omniroute هو false، وبدونه تقبل /v1/chat/completions
    # طلبات بلا مفتاح. القيمة في ~/.omniroute/.env أيضًا.
    env["REQUIRE_API_KEY"] = "true"
    try:
        subprocess.run(["omniroute", "serve", "--no-open", "--daemon",
                        "--port", "20128"], env=env, timeout=120,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                       check=False)
    except (OSError, subprocess.TimeoutExpired):
        print("تحذير: تعذّر تشغيل خادم OmniRoute",
              file=sys.stderr)
        return
    for _ in range(30):
        time.sleep(2)
        if _omniroute_server_up():
            print("خادم OmniRoute شغال على 127.0.0.1:20128",
                  file=sys.stderr)
            return
    print("تحذير: خادم OmniRoute لم يرد بعد تشغيله — قد يفشل توليد السيناريو",
          file=sys.stderr)


def _ensure_protection_tools():
    """أصلح أدوات الحماية وقاعدة ClamAV في الخلفية إن غابت (best-effort).

    إصلاح دائم 2026-11-21: أدوات الحماية الست وقاعدة ClamAV تُمسح مع كل
    ريستارت VM، ولم يكن أي مسار تلقائي يعيدها (setup-env.sh لا يشملها،
    وخطافا الشل يعيدان ملف الخدمة فقط). هذه الدالة تفحصها في كل تشغيل،
    وإن غاب شيء أطلقت حارس البيئة ensure-env.sh --apt-only منفصلًا في
    الخلفية (مع قفل flock يمنع التكرار) وأكملت التشغيل فورًا — أدوات
    الحماية ليست في مسار النشر الحرج، فلا معنى لحظر النشر دقائق في
    انتظار apt. أي فشل صامت ولا يوقف التشغيل أبدًا.
    الفحص على مسارات الـhome (_PROTECTION_TOOL_PATHS) مع
    shutil.which احتياطيًا، والقاعدة في ~/opt/clamav/db (ع14).
    """
    import glob
    missing = [t for t in _PROTECTION_TOOLS
               if not _protection_tool_present(t)]
    db_missing = (not glob.glob(os.path.join(_CLAMAV_DB_DIR, "*.cvd"))
                  and not glob.glob(os.path.join(_CLAMAV_DB_DIR, "*.cld")))
    if not missing and not db_missing:
        return
    script = _ENSURE_ENV_SCRIPT
    if not os.path.isfile(script):
        return
    if not _script_safe_to_run(script):
        # إلى stderr لا stdout — فمخرجات JSON للأوامر
        # (مثل avatar-job --template وcheck --json) تبقى
        # قابلة للقراءة الآلية في بيئة متدهورة (نفس إصلاح
        # _ensure_environment في v0.1.38).
        print("تحذير: سكربت حارس البيئة غير آمن للتشغيل التلقائي "
              "(مالك/صلاحيات) — يُتخطى: %s" % script,
              file=sys.stderr)
        return
    _log_auto_script(script, "أدوات حماية غائبة")
    try:
        subprocess.Popen(
            ["/bin/bash", script, "--apt-only"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL, start_new_session=True,
            close_fds=True)
        print("تحذير: أدوات حماية غائبة (%s)%s — إطلاق إصلاحها في الخلفية"
              % (", ".join(missing) or "لا شيء",
                 " وقاعدة ClamAV غائبة" if db_missing else ""),
              file=sys.stderr)
    except OSError:
        pass


def shutil_which(cmd):
    import shutil
    return shutil.which(cmd) is not None


# ---------------------------------------------------------------- script
SCRIPT_PROMPT = (
    "اكتب عنوان هوك صادم من 8 كلمات بالعامية المصرية لفيديو قصة قصيرة "
    "بعبرة عن: {story}. ثم سطرًا واحدًا كابشن تشويقي لا يكشف النهاية. "
    "أرجع العنوان في السطر الأول والكابشن في السطر الثاني فقط."
)

STORY_TEXTS = {
    "anza": ("عنزة صغيرة ادّعى شيخ أنها معجزة إلهية في القاهرة سنة 1184، "
             "والناس بتركع لها وتجيب لها فستق ولوز وذهب"),
}

FALLBACK_TITLES = {
    # بديل موثق عند فشل OmniRoute: هوك من سيناريو OpenMontage الجاهز.
    # خاص بقصة العنزة فقط؛ أي قصة أخرى لها بديل عام من وصفها.
    "anza": ("عنزة صغيرة بقت أشهر مخلوق في القاهرة!",
             "سنة 1184… عنزة صغيرة بقت أشهر مخلوق في "
             "القاهرة، والناس كانت بتركع لها!"),
}


def _fallback_script(story):
    """هوك/كابشن بديل عند فشل OmniRoute — خاص بالقصة لا عامًا."""
    if story in FALLBACK_TITLES:
        return FALLBACK_TITLES[story]
    desc = STORY_TEXTS.get(story, story)
    return ("قصة حقيقية بعبرة عن: %s" % desc,
            "قصة قصيرة حقيقية عن %s — والنهاية أغرب مما تتخيل." % desc)


def _llm_chat(cfg, prompt, max_tokens=200, temperature=0.7, system=None):
    """استدعاء LLM عبر سلسلة المزودين مع تسجيل الحالة.

    system: موجّه نظام صريح (يُمرَّر كما هو إلى omniroute_client.chat؛
    وبلاه يحمّل chat الموجّه العربي الافتراضي كما كان — فكل الاستدعاءات
    القديمة بلا system تعمل حرفيًا كما اليوم).

    يبني السلسلة من قسم omniroute في config (الموديل، البديل،
    Gemini) ويسجّل كل محاولة مزود في
    runs/llm-provider-state.json (نجاح/فشل + تهدئة الحصة).
    يرجع (النص، المسار، الموديل) كما يرجع omniroute_client.chat.
    """
    cfg_o = cfg.get("omniroute", {}) if isinstance(cfg, dict) else {}
    providers = omniroute_client.providers_from_config(cfg_o)
    runs_dir = None
    try:
        runs_dir = expand(cfg["paths"]["runs_dir"])
    except Exception:
        runs_dir = None
    state = (llm_state.load_state(runs_dir) if runs_dir
             else llm_state.default_state())

    def on_attempt(provider, ok, kind):
        llm_state.record_attempt(state, provider, ok, kind)
        if runs_dir:
            try:
                llm_state.save_state(state, runs_dir)
            except OSError:
                pass

    return omniroute_client.chat(
        prompt, cfg_o.get("model"), cfg_o.get("fallback_model"),
        cfg_o.get("base_url", "http://localhost:20128"),
        max_tokens=max_tokens, temperature=temperature,
        system=system,
        retries=int(cfg_o.get("retries", 1)),
        retry_delay=int(cfg_o.get("retry_delay_seconds", 5)),
        providers=providers, state=state, on_attempt=on_attempt)


def cmd_script(cfg, story, allow_fallback, run_dir=None, lang="ar"):
    # الموجّه حسب اللغة (الموجة الأولى — W4): العربي افتراضيًا حرفيًا
    # كما كان؛ و--lang en يمرّر الموجّه الإنجليزي الأصلي.
    _system = omniroute_client.load_system_prompt(lang)
    prompt = SCRIPT_PROMPT.format(
        story=STORY_TEXTS.get(story, story))
    t0 = time.time()
    try:
        text, via, model = _llm_chat(cfg, prompt,
                                     max_tokens=200, temperature=0.7,
                                     system=_system)
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        result = {"source": "omniroute", "via": via, "model": model,
                  "title": lines[0] if lines else "",
                  "caption": lines[1] if len(lines) > 1 else "",
                  "raw": text,
                  "seconds": round(time.time() - t0, 1)}
        print("العنوان (عبر %s/%s): %s" % (via, model, result["title"]))
    except omniroute_client.OmniRouteError as e:
        print("فشل استدعاء OmniRoute: %s" % e)
        if not allow_fallback:
            return None, {"source": "omniroute", "status": "failed",
                          "error": str(e),
                          "seconds": round(time.time() - t0, 1)}
        # بديل موثق: هوك من سيناريو OpenMontage الجاهز (خاص بالقصة)
        fb_title, fb_caption = _fallback_script(story)
        result = {"source": "fallback:openmontage-script",
                  "title": fb_title,
                  "caption": fb_caption,
                  "error": str(e),
                  "seconds": round(time.time() - t0, 1)}
        print("استُخدم البديل من سيناريو OpenMontage الجاهز: %s"
              % result["title"])
    _meta_llm = {}

    def _chat(prompt):
        text, _via, _model = _llm_chat(cfg, prompt,
                                       max_tokens=200, temperature=0.7,
                                       system=_system)
        _meta_llm["via"] = _via
        _meta_llm["model"] = _model
        return text
    meta = script_meta_lib.generate_publish_meta(
        {"title": result["title"],
         "text": STORY_TEXTS.get(story, story)}, chat_fn=_chat)
    result["publish_meta"] = meta
    result["publish_meta_llm_via"] = _meta_llm.get("via")
    result["publish_meta_llm_model"] = _meta_llm.get("model")
    print("وصف النشر: %s" % meta["description"])
    print("الهاشتاغات: %s" % " ".join(meta["hashtags"]))
    if run_dir:
        with open(os.path.join(run_dir, "script-ai.json"), "w",
                  encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
    return result, result


# --------------------------------------------------------------- produce
def cmd_produce(cfg, project, run_dir):
    root = expand(cfg["openmontage"]["root"])
    proj_path = openmontage_stage.find_project(root, project)
    manifest = openmontage_stage.stage(
        proj_path, run_dir, cfg["video"]["image_clip_seconds"])
    print("جُهزت %d صورة، سرد %.1f ثانية، %d عبارة كتابة"
          % (len(manifest["images"]), manifest["narration_duration"],
             len(manifest["phrases"])))
    return manifest


# ------------------------------------------- مقروئية الكابشن (v0.1.55)
def _format_ass_time(seconds):
    """نسّق ثوانيًا كوقت ASS (H:MM:SS.cc) لسطر Dialogue مولَّد محليًا."""
    total_cs = int(round(float(seconds) * 100))
    hours, rem = divmod(total_cs, 360000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return "%d:%02d:%02d.%02d" % (hours, minutes, secs, cs)


def _phrases_ass_text(phrases):
    """حوّل عبارات {start,end,text} إلى نص ASS صالح للتحليل.

    العبارات هي نفسها الممرَّرة إلى الكابشنات وقت التجميع،
    فالقياس على النص المولَّد فعلًا لا على ملف قديم.
    """
    lines = [
        "[Script Info]",
        "Title: captions",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, "
        "MarginV, Effect, Text",
    ]
    for phrase in phrases or []:
        try:
            start = float(phrase.get("start"))
            end = float(phrase.get("end"))
        except (TypeError, ValueError, AttributeError):
            continue
        text = str(phrase.get("text") or "").replace("\n", " ").strip()
        if not text:
            continue
        lines.append("Dialogue: 0,%s,%s,Default,,0,0,0,,%s"
                     % (_format_ass_time(start),
                        _format_ass_time(end), text))
    return "\n".join(lines) + "\n"


def _readability_summary(report, formatted, ass_path, source):
    """لخّص تقرير المقروئية في قاموس JSON صالح للسجل والمانيفست."""
    def _short(phrase):
        return {"text": phrase["text"], "start": phrase["start"],
                "end": phrase["end"], "cps": round(phrase["cps"], 1)}
    return {"ass_path": ass_path, "source": source,
            "total": report["total"],
            "flashing": [_short(p) for p in report["flashing"]],
            "borderline": [_short(p) for p in report["borderline"]],
            "max_cps": round(report["max_cps"], 1),
            "median_cps": round(report["median_cps"], 1),
            "report": formatted}


def _print_readability(summary):
    """اطبع تقرير المقروئية (تحذير + تقرير فقط — لا أثر في النتيجة)."""
    print("مقروئية الكابشن:")
    for line in summary["report"].splitlines():
        print("  " + line)


def _check_phrases_readability(phrases):
    """حلّل عبارات الكابشن بمقياس المقروئية (تحذير فقط).

    استيراد كسول للوحدة؛ وأي عطل (غياب الوحدة، عبارات تالفة)
    يطبع تحذيرًا ويعيد None — لا يفشل التجميع أبدًا ولا يلمس
    أي ملف (الفحص قراءة فقط على نص مبني في الذاكرة).
    """
    try:
        from lib import caption_readability as readability_lib
    except ImportError:
        print("تحذير: وحدة فحص مقروئية الكابشن غير متاحة — "
              "تخطّى الفحص")
        return None
    try:
        report = readability_lib.analyze_ass_text(
            _phrases_ass_text(phrases))
    except Exception as e:
        print("تحذير: تعذّر فحص مقروئية الكابشن (%s)" % e)
        return None
    return _readability_summary(
        report, readability_lib.format_report(report), None, "phrases")


# -------------------------------------------------------------- assemble
def _choose_opening_hook(title, story_text=None):
    """اختر هوك أول ثانيتين عبر lib.ab.best_hook (بلا شبكة —
    البديل المحلي فقط): العنوان ضد 3 مرشحين بدرجة DNA، ولا
    يُستبدل العنوان إلا بتفوق ≥ هامش 2. يطبع سطر سجل عربيًا
    بالهوك المختار ودرجة DNA والمصدر، ويرجع (الهوك، قاموس
    الدرجة). (جولة يوتيوب للربح 2026-11-30 — §7: أول ثانيتين
    أكبر رافعة.)"""
    hook, score, source = ab_lib.best_hook(title,
                                           story_text=story_text)
    print("الهوك المختار لأول ثانيتين: «%s» (درجة DNA %s/%s — "
          "المصدر: %s)"
          % (hook, score.get("total"), score.get("max"),
             "العنوان" if source == "title" else "مقترح"))
    return hook, score


def _resolve_grade(cfg, grade):
    """درجة الإنتاج الفعلية: صريحة إن مُرّرت، وإلا video.grade
    من الإعدادات (الافتراضي match — المظهر الموحد المعتمد
    2026-12-18 «احسن»). "none"/"" تعني بلا تدرج صراحة."""
    if grade is None:
        grade = (cfg.get("video") or {}).get("grade")
    if grade in ("", "none"):
        return None
    return grade


def cmd_assemble(cfg, run_dir, title, out_path, watermark_on=True,
                 cards_dir=None, grade=None, sfx_events=(),
                 overlays=(), assets_dir=None, no_title=False):
    """تجميع وتصدير، ثم (افتراضيًا) شعار الصفحة أعلى اليمين، ثم
    بطاقات الاقتباس الختامية إن أُعطي مجلدها. البطاقات تحمل الشعار
    أصلًا، فتُلحق بعد الشعار. المدة الكلية المستهدفة 50-60 ثانية:
    المحتوى 41-51 ثانية + 9 ثوانٍ بطاقات. الأصول الاختيارية
    (sfx_events/overlays/assets_dir) تُطبَّق بعد الإنهاء
    عبر lib/assets.py؛ وبلا أي منها لا يُستدعى شيء.
    no_title=True (جولة v0.1.62): لا يُحرق عنوان الهوك في Concat
    (title=None) ولا يدّعي البيان الجانبي عنوانًا محروقًا، فيبقى
    hook-title لاحقًا ممكنًا بلا رفض من حارس التضاعف.
    """
    manifest_path = os.path.join(run_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise concat_mcp.ConcatError("ملف البيان غير موجود — شغّل "
                                     "produce أولًا: %s" % manifest_path)
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    concat_assets_dir = os.path.join(run_dir, "assets")
    concat_bin = expand(cfg["concat"]["bin"])
    if not os.path.isfile(concat_bin):
        raise concat_mcp.ConcatError("ثنائي Concat غير موجود: %s"
                                     % concat_bin)
    projects_root = expand(cfg["concat"]["projects_dir"])
    project_name = "studio-" + os.path.basename(run_dir.rstrip("/"))
    log_path = os.path.join(run_dir, "concat-mcp.jsonl")
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    # هوك أول ثانيتين (جولة يوتيوب للربح 2026-11-30): الهوك
    # المختار (عنوان أو منافس متفوق بهامش) هو العنوان المحروق
    # — ومسار no_title=True بلا أي تغيير إطلاقًا.
    hook_score = None
    opening_hook = None
    burn_title = title
    if not no_title and title:
        burn_title, _hook_score = _choose_opening_hook(
            title, story_text=manifest.get("full_text"))
        opening_hook = burn_title
        hook_score = _hook_score.get("total")
    out = concat_mcp.assemble(
        concat_bin, projects_root, project_name, concat_assets_dir,
        manifest, None if no_title else burn_title, out_path, cfg["video"],
        log_path)
    print("صُدّر الفيديو: %s (%.0f ثانية تصدير)"
          % (out, time.time() - t0))
    out = _apply_grade(out, grade, cfg)
    out = _finish_video(out, watermark_on, cards_dir)
    if sfx_events or overlays:
        # أصول اختيارية (مؤثرات/طبقات) في المكان نفسه —
        # الاستيراد كسول لأن lib/assets.py وحدة اختيارية قد لا
        # تكون موجودة بعد؛ وبلا أعلام لا يُستدعى apply_assets
        # إطلاقًا فيبقى سلوك اليوم نفسه.
        from lib import assets as assets_lib
        out = assets_lib.apply_assets(
            out, out, sfx=tuple(sfx_events or ()),
            overlays=tuple(overlays or ()), assets_dir=assets_dir)
    _write_assemble_manifest(cfg, run_dir, None if no_title else burn_title,
                             out, "concat", no_title=no_title,
                             hook_score=hook_score,
                             opening_hook=opening_hook)
    return out, round(time.time() - t0, 1)


def _write_assemble_manifest(cfg, run_dir, title, out_path,
                               backend, source="studio", no_title=False,
                               hook_score=None, opening_hook=None,
                               subscribe_cta_text=None):
    """اكتب بيان مصدر الفيديو بعد التجميع (جولة v0.1.37).

    يقرأ بيان الإنتاج (run_dir/manifest.json: الهوك والعبارات
    والنص الكامل) وسيناريو الذكاء (script-ai.json: العنوان).
    لا يفشل التجميع أبدًا — أي عطل يُطبع تحذيرًا فقط.
    no_title=True (جولة v0.1.62): لم يُحرق أي عنوان، فلا يُكتب
    عنوان في البيان — وإلا رفض حارس hook-title (lib/hook_title.py)
    حرق الهوك لاحقًا ظنًا أن العنوان محروق أصلًا.
    hook_score/opening_hook (جولة يوتيوب للربح 2026-11-30):
    درجة DNA للهوك المختار لأول ثانيتين ونصه — تُسجَّلان في
    extra (hook_score/opening_hook)، وعنوان البيان هو الهوك
    المحروق نفسه (ما يقرأه حارس hook-title).
    subscribe_cta_text: نص دعوة الاشتراك المحروقة أصليًا
    (خلفية MLT) — يُسجَّل في extra.subscribe_cta فيقرأه حارس
    دعوة الاشتراك (lib/hook_title.detect_burned_subscribe_cta).
    """
    try:
        produce = {}
        produce_path = os.path.join(run_dir, "manifest.json")
        if os.path.isfile(produce_path):
            with open(produce_path, encoding="utf-8") as f:
                produce = json.load(f)
        script = {}
        script_path = os.path.join(run_dir, "script-ai.json")
        if os.path.isfile(script_path):
            with open(script_path, encoding="utf-8") as f:
                script = json.load(f)
        hook = produce.get("hook") or script.get("title") or title or ""
        scenes = []
        for i, phrase in enumerate(produce.get("phrases") or [], 1):
            start = phrase.get("start") or 0
            end = phrase.get("end") or 0
            scenes.append({"scene": i, "start": start, "end": end,
                           "duration": round(end - start, 2),
                           "text": phrase.get("text", "")})
        narration = {}
        if produce.get("narration"):
            narration = {
                "voice": (cfg.get("narration") or {}).get("voice", "piper"),
                "atempo": (cfg.get("narration") or {}).get("atempo", 1.0),
                "duration_seconds": produce.get("narration_duration")}
            # تسجيل مسار السرد (جولة Mimvox — W4): بيان الإنتاج
            # يحمل «narration» مسارًا نسبيًا إلى run_dir
            # (assets/audio/narration-full.wav)؛ يُسجَّل مطلقًا
            # في بيان المصدر ليقرأه أمر redub كـstem. بلا ملف
            # موجود لا يُسجَّل شيء (البيان القديم يبقى كما هو).
            if isinstance(produce.get("narration"), str):
                _narr_path = os.path.abspath(os.path.join(
                    run_dir, produce["narration"]))
                if os.path.isfile(_narr_path):
                    narration["file"] = _narr_path
        # مقروئية الكابشن (جولة v0.1.55): عبارات الإنتاج هي نفسها
        # الممرَّرة إلى الكابشنات وقت التجميع — تحذير + تقرير فقط،
        # لا يفشل التجميع أبدًا؛ وتُسجَّل النتيجة في بيان المصدر.
        readability = _check_phrases_readability(
            produce.get("phrases") or [])
        if readability is not None:
            _print_readability(readability)
        extra = {"backend": backend,
                 "project": produce.get("project"),
                 "script_source": script.get("source")}
        if hook_score is not None:
            extra["hook_score"] = hook_score
        if opening_hook:
            extra["opening_hook"] = opening_hook
        if subscribe_cta_text:
            extra["subscribe_cta"] = subscribe_cta_text
        if readability is not None:
            extra["caption_readability"] = readability
        # عنوان البيان هو العنوان المحروق الذي يقرأه حارس
        # hook-title — فبلا حرق (no_title) يبقى فارغًا حتى لو
        # حمل السيناريو عنوانًا؛ وحقل hook وحده لا يفعّل الحارس.
        # والهوك المختار لأول ثانيتين (opening_hook) هو المحروق
        # فعلًا فيقدَّم على عنوان السيناريو.
        man_title = "" if no_title else (opening_hook
                                         or script.get("title")
                                         or title or "")
        man = manifest_lib.build_manifest(
            out_path, title=man_title,
            hook=hook, story=produce.get("full_text", ""),
            source=source, scenes=scenes,
            phrases=produce.get("phrases") or [],
            narration=narration,
            extra=extra)
        path = manifest_lib.write_manifest(out_path, man)
        print("بيان المصدر: %s" % path)
        return path
    except Exception as e:
        print("تحذير: تعذرت كتابة بيان المصدر (%s) — الفيديو سليم" % e)
        return None


def _finish_video(out_path, watermark_on=True, cards_dir=None):
    """خطوة الإنهاء المشتركة لكل الخلفيات: شعار ثم بطاقات ختامية."""
    out = out_path
    if watermark_on:
        t0 = time.time()
        watermark.apply_watermark(out, out)
        print("أُضيف شعار الصفحة أعلى اليمين (%.0f ثانية)"
              % (time.time() - t0))
    if cards_dir:
        cards = watermark.find_cards(cards_dir)
        t0 = time.time()
        tmp = out + ".cards-tmp.mp4"
        watermark.append_quote_cards(out, cards, tmp)
        os.replace(tmp, out)
        print("أُلحقت %d بطاقات اقتباس ختامية (%.0f ثانية)"
              % (len(cards), time.time() - t0))
    # إصلاح تلقائي لفجوات الصمت (الجولة 6 بند 3): إن فشل فحص
    # الصمت فقط، امزج ضجيجًا ورديًا خافتًا وأعد الفحص؛ أي فشل
    # آخر (مدة/مقاس/شعار) يُترك كما هو. الفشل هنا لا يفشل
    # التجميع — يُطبع تحذير ويُترك الفيديو الأصلي.
    try:
        result = check_lib.run_checks(out)
        silence = next(c for c in result["checks"]
                       if c["name"] == "الصمت عند الفواصل")
        if not silence["ok"]:
            fixed = fix_audio_lib.fix_silence_gaps(
                out, min_seconds=4.0 if result["long"] else 1.0)
            print(fix_audio_lib.format_report(fixed))
            out = fixed["output"]
    except Exception as e:
        print("تعذر الإصلاح التلقائي للصمت (%s) — يُترك الفيديو "
              "كما هو" % e)
    return out


def cmd_assemble_headless(cfg, run_dir, title, out_path,
                          watermark_on=True, cards_dir=None, grade=None):
    """تجميع عبر نواة headless-editor (خلفية بديلة لـConcat).

    يبني مشروع JSON من البيان ويستدعي `editor.py render`؛ يحفظ
    المشروع في run_dir/headless-project.json. Concat يبقى الافتراضي.
    """
    manifest_path = os.path.join(run_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise headless_stage.HeadlessError(
            "ملف البيان غير موجود — شغّل produce أولًا: %s"
            % manifest_path)
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    assets_dir = os.path.join(run_dir, "assets")
    editor_path = expand(cfg["headless"]["editor"])
    project_path = os.path.join(run_dir, "headless-project.json")
    project = headless_stage.build_project(manifest, title, assets_dir,
                                           cfg["video"])
    with open(project_path, "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=2, allow_nan=False)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    result = headless_stage.render_project(editor_path, project_path,
                                           out_path)
    print("صُدّر الفيديو عبر headless-editor: %s (%.0f ثانية ريندر، "
          "%.1f ميجا)" % (result["output"], result["seconds"],
                          result["size_bytes"] / (1024 * 1024)))
    out = _apply_grade(result["output"], grade, cfg)
    out = _finish_video(out, watermark_on, cards_dir)
    _write_assemble_manifest(cfg, run_dir, title, out, "headless")
    return out, result["seconds"]


def cmd_assemble_mlt(cfg, run_dir, title, out_path,
                     watermark_on=True, cards_dir=None, grade=None):
    """تجميع عبر MLT/melt (خلفية بديلة لـConcat — تايم لاين XML).

    يبني ملف .mlt من البيان ويستدعي `melt`؛ يحفظ المشروع في
    run_dir/mlt-project.mlt (يُفتح في Kdenlive/Shotcut لاحقًا).
    Concat يبقى الافتراضي.
    """
    manifest_path = os.path.join(run_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise mlt_stage.MltError(
            "ملف البيان غير موجود — شغّل produce أولًا: %s"
            % manifest_path)
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    assets_dir = os.path.join(run_dir, "assets")
    # قص الصور لتملأ الإطار (بلا أشرطة سوداء) — نسخ بمقاس الإطار
    # في run_dir/mlt-images بجانب ملف .mlt.
    fill_dir = os.path.join(run_dir, "mlt-images")
    mlt_stage.prepare_fill_images(
        manifest, assets_dir, fill_dir,
        int(cfg["video"]["width"]), int(cfg["video"]["height"]))
    mlt_path = os.path.join(run_dir, "mlt-project.mlt")
    # هوك أول ثانيتين (جولة يوتيوب للربح 2026-11-30): الهوك
    # المختار هو العنوان المحروق — بهندسة النطاق الأوسط 0–3ث
    # (as_hook_title=True) بدل عنوان الأسفل الافتراضي 0–4ث،
    # ومع دعوة اشتراك في آخر 3 ثوانٍ (subscribe_cta=True).
    hook_score = None
    opening_hook = None
    burn_title = title
    if title:
        burn_title, _hook_score = _choose_opening_hook(
            title, story_text=manifest.get("full_text"))
        opening_hook = burn_title
        hook_score = _hook_score.get("total")
    # إلغاء موضوع التحرك (قرار المستخدم 2026-12-17
    # «الغي موضوع التحرك»): صور ثابتة دائمًا في خط
    # الفيديوهات — لا حركة كاميرا ولا بارالاكس ولا تحريك
    # أشخاص، وتُتجاهل أي moments/motion في البيان.
    _moments = None
    xml_text = mlt_stage.build_mlt(manifest, burn_title, assets_dir,
                                   cfg["video"], images_dir=fill_dir,
                                   as_hook_title=True,
                                   subscribe_cta=True,
                                   moments=_moments,
                                   # أسماء سفلية محروقة أسفل الصورة
                                   # بعد ثانيتين (2026-12-17)؛ بلا
                                   # حقل في البيان تُستخرج من عبارات
                                   # السرد الموقوتة داخل build_mlt.
                                   lower_thirds=manifest.get(
                                       "lower_thirds",
                                       manifest.get("characters")))
    with open(mlt_path, "w", encoding="utf-8") as f:
        f.write(xml_text)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    result = mlt_stage.render_mlt(mlt_path, out_path)
    print("صُدّر الفيديو عبر MLT/melt: %s (%.0f ثانية ريندر، %.1f ميجا)"
          % (result["output"], result["seconds"],
             result["size_bytes"] / (1024 * 1024)))
    out = _apply_grade(result["output"], grade, cfg)
    out = _finish_video(out, watermark_on, cards_dir)
    _write_assemble_manifest(cfg, run_dir, burn_title, out, "mlt",
                             hook_score=hook_score,
                             opening_hook=opening_hook,
                             subscribe_cta_text=(
                                 hook_title_lib.SUBSCRIBE_CTA_TEXT))
    return out, result["seconds"]


def _apply_grade(out_path, grade, cfg=None):
    """طبّق preset لونيًا بعد الريندر وقبل الشعار (الشعار لا يُدرَّج).

    الدرجة تُحلّ بـ_resolve_grade: صريحة أو video.grade من
    الإعدادات (الافتراضي match — المظهر الموحد المعتمد
    2026-12-18 «احسن»)؛ "none" تعني بلا تدرج.
    بلا درجة محلولة يُعاد المسار كما هو.
    """
    grade = _resolve_grade(cfg or {}, grade)
    if not grade:
        return out_path
    result = lut_grade_lib.apply_lut(out_path, grade)
    print(lut_grade_lib.format_report(result))
    return result["output"]


def cmd_assemble_openreel(cfg, run_dir, title, out_path,
                          watermark_on=True, cards_dir=None, grade=None):
    """تجميع عبر الوضع التلقائي لـOpenReel (خلفية بديلة ثالثة).

    يبني مشروع openreel-auto v1 JSON من البيان ويستدعي
    `render.py`؛ يحفظ المشروع في run_dir/openreel-project.json.
    Concat يبقى الافتراضي — وهذه الخلفية أبطأ (~3× الزمن
    الحقيقي بلا GPU) لكنها تقبل مشاريع openreel-edit من المحرر.
    """
    manifest_path = os.path.join(run_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise openreel_lib.OpenReelError(
            "ملف البيان غير موجود — شغّل produce أولًا: %s"
            % manifest_path)
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    assets_dir = os.path.join(run_dir, "assets")
    render_path = expand(cfg["openreel"]["render"])
    project_path = os.path.join(run_dir, "openreel-project.json")
    project = openreel_lib.build_project(manifest, title, assets_dir,
                                         cfg["video"])
    with open(project_path, "w", encoding="utf-8") as f:
        json.dump(project, f, ensure_ascii=False, indent=2, allow_nan=False)
    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    result = openreel_lib.render_project(render_path, project_path,
                                         out_path)
    print("صُدّر الفيديو عبر OpenReel: %s (%.0f ثانية ريندر، %.1f ميجا)"
          % (result["output"], result["seconds"],
             result["size_bytes"] / (1024 * 1024)))
    out = _apply_grade(result["output"], grade, cfg)
    out = _finish_video(out, watermark_on, cards_dir)
    _write_assemble_manifest(cfg, run_dir, title, out, "openreel")
    return out, result["seconds"]


# ------------------------------------------------------------ clean-audio
def cmd_clean_audio(cfg, input_path, output_path, threshold, margin, force):
    """قص صمت الصوت الخام عبر Auto-Editor (خطوة اختيارية).

    للصوت الخام قبل التجميع فقط — أبدًا على السرد النهائي
    (وقفاته مقصودة دراميًا). يطبع تحذيرًا بذلك في كل تشغيل.
    """
    print("تحذير: هذه الخطوة للصوت الخام فقط — لا تستخدمها على السرد "
          "النهائي (وقفاته مقصودة دراميًا والكتابة مبنية عليها).")
    try:
        import subprocess as _sp
        before = _sp.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration", "-of",
             "default=noprint_wrappers=1:nokey=1", input_path],
            capture_output=True, text=True, errors="replace", timeout=30)
        dur_before = float(before.stdout.strip())
    except Exception:
        dur_before = None
    result = autoedit.clean_audio(
        input_path, output_path, threshold=threshold, margin=margin,
        force=force,
        studio_dir=os.path.dirname(os.path.abspath(__file__)))
    try:
        import subprocess as _sp
        after = _sp.run(
            ["ffprobe", "-v", "error", "-show_entries",
             "format=duration", "-of",
             "default=noprint_wrappers=1:nokey=1", output_path],
            capture_output=True, text=True, errors="replace", timeout=30)
        dur_after = float(after.stdout.strip())
    except Exception:
        dur_after = None
    if dur_before is not None and dur_after is not None:
        print("نُظّف الصوت: %.2f ث ← %.2f ث (%.1f ثانية عمل)"
              % (dur_before, dur_after, result["seconds"]))
    else:
        print("نُظّف الصوت: %s (%.1f ثانية عمل)"
              % (result["output"], result["seconds"]))
    return result


# ------------------------------------------------------------ fx
def cmd_fx(cfg, image, output, duration, text, audio, zoom_to, fontsize):
    """تركيبة MoviePy اختيارية: Ken Burns + نص عربي متحرك + صوت.

    يعمل فقط من بيئة MoviePy (والا فشل برسالة واضحة).
    """
    result = moviepy_fx.render_fx(
        image, output, duration, text=text, audio_path=audio,
        zoom_to=zoom_to, fontsize=fontsize)
    print("رُكّبت التركيبة: %s (%.1f ثانية عمل، %.1f ميجا)"
          % (result["output"], result["seconds"],
             result["size_bytes"] / 1024 / 1024))
    return result


# ------------------------------------------------------------ karaoke-ass
def cmd_karaoke_ass(cfg, audio, ass_path, model, max_chars, lang="ar"):
    """كابشنات كاريوكي (كلمة-بكلمة) من faster-whisper — منطق Capite
    مُعاد تنفيذه (انظر lib/capite_captions.py). خيار تجريبي فقط؛
    راجع النص قبل النشر (small يخطئ في ~22% من الكلمات).
    مع lang="en" (الموجة الأولى — W5): النسخ إنجليزي والملف
    يُبنى بالمسار اللاتيني LTR (words_to_latin_ass) بدل مسار
    الكاريوكي العربي — والموضع أسفل الصورة فقط في المسارين."""
    lang = i18n_lib.normalize_lang(lang)
    if lang == "en":
        words, text = whisper_captions.transcribe_words(
            audio, model=model, language="en")
        if not words:
            raise capite_captions.CapiteError(
                "لم يسمع whisper أي كلام في: %s" % audio)
        ass_text, groups = latin_captions.words_to_latin_ass(words)
        out_dir = os.path.dirname(os.path.abspath(ass_path))
        os.makedirs(out_dir, exist_ok=True)
        with open(ass_path, "w", encoding="utf-8") as f:
            f.write(ass_text)
        n_words = sum(len(ln) for g in groups for ln in g["lines"])
        print("كُتبت %d كلمة لاتينية (LTR) في %d مجموعة في %s"
              % (n_words, len(groups), ass_path))
        print("النص المسموع: %s" % text)
        print("راجع النص قبل النشر — حتى موديل small يخطئ في ~22% "
              "من كلمات سرد Piper (WHISPER-TEST.md).")
        return groups
    groups, text = capite_captions.karaoke_ass(
        audio, ass_path, model=model, max_chars=max_chars)
    n_words = sum(len(ln) for g in groups for ln in g["lines"])
    print("كُتبت %d كلمة في %d مجموعة في %s"
          % (n_words, len(groups), ass_path))
    print("النص المسموع: %s" % text)
    print("راجع النص قبل النشر — حتى موديل small يخطئ في ~22% من "
          "كلمات سرد Piper (WHISPER-TEST.md).")
    return groups


# ------------------------------------------------------------ trim
def cmd_trim(cfg, input_path, output_path, start, end, duration, exact):
    """قص مقطع بلا إعادة ترميز (ما يعادل LosslessCut تحت الغطاء).

    البداية/النهاية تلتصق بحدود الإطارات (±~0.2 ث)؛ --exact
    يعيد الترميز لقطع دقيق بالإطار.
    """
    result = trim.trim_lossless(input_path, output_path, start=start,
                                end=end, duration=duration, exact=exact)
    got = result["out_duration"]
    print("قُصّ المقطع: %s (المطلوب %.2f ث، الناتج %.2f ث، %.1f ثانية "
          "عمل)%s"
          % (result["output"], result["duration"],
             got if got is not None else -1, result["seconds"],
             " — إعادة ترميز دقيقة" if exact else " — بلا إعادة ترميز"))
    if not exact:
        print("ملحوظة: القص بلا إعادة ترميز يلتصق بحدود الإطارات "
              "(±~0.2 ث)؛ استخدم --exact لقطع دقيق بالإطار.")
    return result


# ------------------------------------------------------------ thumbnail
def cmd_thumbnail(cfg, video_path, hook, out_path, at_seconds=None,
                  width=thumbnail.WIDTH, height=thumbnail.HEIGHT,
                  fontsize=thumbnail.FONTSIZE,
                  margin_v=thumbnail.MARGIN_V, max_chars=20):
    out, at, lines = thumbnail.make_thumbnail(
        video_path, hook, out_path, at_seconds, width=width, height=height,
        fontsize=fontsize, margin_v=margin_v, max_chars=max_chars)
    w, h = thumbnail.probe_image(out)
    print("صورة مصغرة: %s (%dx%d، لقطة عند %.1f ثانية)" % (out, w, h, at))
    print("نص الهوك: %s" % " / ".join(lines))
    return out


# ------------------------------------------------------------------- run
def _request_chat_fn(cfg):
    """chat_fn لتدفق request: نص فقط فوق _llm_chat (جولة v0.1.43)."""
    def chat_fn(prompt):
        text, _via, _model = _llm_chat(cfg, prompt,
                                       max_tokens=800, temperature=0.7)
        return text
    return chat_fn


def _request_run_fn(cfg):
    """run_fn لتدفق request: غلاف فوق cmd_run (جولة v0.1.43).

    بلا مشروع OpenMontage جاهز يرفع NoProjectError فيتحول الطلب
    إلى «queued» (القصة محفوظة في الطابور) بدل فشل كاذب — بناء
    مشروع من نص حر لا يوجد في الشجرة بعد (بند لاحق موثَّق).
    """
    def run_fn(cfg, story_text, title, project, out_path,
               allow_fallback, queue_number):
        project = project or (KNOWN_PROJECTS.get(queue_number)
                              or (None, None))[1]
        if not project:
            raise request_flow.NoProjectError(queue_number, title)
        slug = request_flow.extract_title(story_text)
        rc = cmd_run(cfg, slug, project, out_path, allow_fallback)
        if rc != 0:
            raise request_flow.RequestFlowError(
                "فشل خط الإنتاج (cmd_run رجع %d)" % rc)
        return out_path
    return run_fn


def cmd_run(cfg, story, project, out_path, allow_fallback, dry_run=False,
            backend="concat", watermark_on=True, cards_dir=None,
            grade=None, lang="ar", resume=None, voice=None, out=None):
    runs_dir = expand(cfg["paths"]["runs_dir"])
    if backend not in ("concat", "headless", "mlt", "openreel"):
        return _emit_err(
            out, i18n_lib.t("run_unknown_backend", lang, backend),
            hint="الخلفيات المتاحة: concat أو headless أو mlt أو "
                 "openreel",
            code=1)
    # صوت الراوي (الموجة الأولى — W3): --voice قد يكون اسم محرك أو
    # اسم موديل Piper رجاليًا؛ والاسم غير المعروف أو غير الذكوري
    # يُرفض بخطأ واضح قبل أي خطوة. السرد نفسه من أصول مشروع
    # OpenMontage الجاهز، فالصوت هنا يُتحقق منه ويُسجَّل في سجل
    # التشغيل (ولا يُعاد تركيب سرد المشروع الجاهز في هذا الأمر).
    try:
        _run_engine, _run_model = _resolve_voice_arg(voice)
    except ValueError as e:
        return _emit_err(out, str(e),
                         hint="الصوت: piper أو gtts أو supertonic-M1 "
                              "(أو اسم موديل Piper رجالي)",
                         code=2)
    voice_engine = _run_engine or _default_voice(cfg)
    if dry_run:
        # وضع تجريبي: يطبع ما سيفعله التشغيل دون استدعاء أي طبقة.
        root = expand(cfg["openmontage"]["root"])
        proj = os.path.join(root, "projects", project)
        print(i18n_lib.t("run_dry_header", lang))
        print("اللغة: %s — صوت السرد: %s%s"
              % (lang, voice_engine,
                 " (%s)" % _run_model if _run_model else ""))
        print(i18n_lib.t("run_dry_scenario", lang, story,
                         cfg["omniroute"]["model"],
                         cfg["omniroute"].get("fallback_model"),
                         cfg["omniroute"].get("retries", 1)))
        print(i18n_lib.t("run_dry_fallback_line", lang,
                         i18n_lib.t("run_dry_fallback_allowed", lang)
                         if allow_fallback
                         else i18n_lib.t("run_dry_fallback_denied", lang)))
        print(i18n_lib.t("run_dry_produce", lang, proj,
                         i18n_lib.t("run_dry_exists", lang)
                         if os.path.isdir(proj)
                         else i18n_lib.t("run_dry_missing", lang)))
        print(i18n_lib.t("run_dry_assemble", lang, backend, out_path,
                         int(cfg["video"]["width"]),
                         int(cfg["video"]["height"])))
        print(i18n_lib.t("run_dry_logo", lang,
                         i18n_lib.t("run_dry_logo_yes", lang)
                         if watermark_on
                         else i18n_lib.t("run_dry_logo_no", lang)))
        print(i18n_lib.t("run_dry_cards", lang,
                         cards_dir
                         or i18n_lib.t("run_dry_cards_no", lang)))
        if grade:
            print(i18n_lib.t("run_dry_grade", lang, grade,
                             lut_grade_lib.PRESETS[grade]))
        if backend == "concat":
            print(i18n_lib.t("run_dry_concat_bin", lang,
                             expand(cfg["concat"]["bin"]),
                             i18n_lib.t("run_dry_exists", lang)
                             if os.path.isfile(expand(cfg["concat"]["bin"]))
                             else i18n_lib.t("run_dry_missing", lang)))
        elif backend == "headless":
            print(i18n_lib.t("run_dry_headless", lang,
                             expand(cfg["headless"]["editor"]),
                             i18n_lib.t("run_dry_exists", lang)
                             if os.path.isfile(
                                 expand(cfg["headless"]["editor"]))
                             else i18n_lib.t("run_dry_missing", lang)))
        elif backend == "mlt":
            print(i18n_lib.t("run_dry_melt", lang,
                             i18n_lib.t("run_dry_exists", lang)
                             if shutil_which("melt")
                             else i18n_lib.t("run_dry_missing", lang)))
        if backend == "openreel":
            print(i18n_lib.t("run_dry_openreel", lang,
                             expand(cfg["openreel"]["render"]),
                             i18n_lib.t("run_dry_exists", lang)
                             if os.path.isfile(
                                 expand(cfg["openreel"]["render"]))
                             else i18n_lib.t("run_dry_missing", lang)))
        print(i18n_lib.t("run_dry_rundir", lang, runs_dir))
        return _emit_ok(out, {"dry_run": True, "story": story,
                              "project": project, "backend": backend,
                              "voice": voice_engine,
                              "voice_model": _run_model,
                              "run_dir": runs_dir})
    # تعليم التشغيلات المنقطعة من جولات سابقة (جولة v0.1.41 —
    # بند 6): أي تشغيل ما زال running مع boot_id مختلف أو
    # عملية ميتة يُعلَّم crashed فيُستأنف لاحقًا.
    run_record.detect_crashed(runs_dir)
    _resume_plan = None
    if resume:
        # استئناف تشغيل منقطع: لا سجل جديد ولا مجلد جديد؛
        # الخطوات المكتملة تُتخطى فقط، والمدخلات الأصلية
        # تُستعاد من نقطة التفتيش عند غياب أعلام CLI.
        try:
            _record_path, _resume_plan = run_resume.prepare_resume(
                runs_dir, resume)
        except run_resume.ResumeError as e:
            return _emit_err(out, "تعذّر الاستئناف: %s" % e,
                             hint="أعد المحاولة بلا --resume أو افحص "
                                  "سجل التشغيل المنقطع",
                             code=1)
        _ra = _resume_plan["resume_args"]
        story = story or _ra["story"]
        project = project or _ra["project"]
        backend = _ra["backend"] or backend
        out_path = out_path or _ra["out_path"]
        if _ra["watermark"] is not None:
            watermark_on = _ra["watermark"]
        cards_dir = cards_dir or _ra["cards_dir"]
        grade = grade or _ra["grade"]
        lang = _ra["lang"] or lang
        if _ra["allow_fallback"] is not None:
            allow_fallback = _ra["allow_fallback"]
        run_id = _resume_plan["run_id"]
        run_dir = _resume_plan["run_dir"]
        log = {"run": run_id, "story": story, "project": project,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": {},
               "cost_usd": 0.0, "resumed": True,
               "resume_count": _resume_plan["resume_count"] + 1}
        print(i18n_lib.t("run_started", lang, run_id))
        print("استئناف من الخطوة: %s" % _resume_plan["next_step"])
    else:
        run_id, run_dir = new_run(runs_dir, story)
        log = {"run": run_id, "story": story, "project": project,
               "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": {},
               "cost_usd": 0.0}
        print(i18n_lib.t("run_started", lang, run_id))
        # سجل تشغيل (جولة v0.1.37): الإعدادات المحلولة قبل التنفيذ.
        _settings = run_record.resolve_settings(
            cfg, {"backend": backend, "grade": grade,
                  "watermark": watermark_on, "story": story,
                  "project": project})
        run_record.print_settings(_settings)
        _record_path, _ = run_record.begin_record(
            runs_dir, "run", _settings, run_id=run_id)
    log["voice"] = voice_engine
    log["voice_model"] = _run_model
    # سجل تشغيل بنيوي (جولة الأنماط W5b): ملف JSON واحد
    # runs/run-log-<معرّف>.json بمعرّف ارتباط وتوقيت المراحل
    # ورموز الأخطاء؛ لا يغيّر أي مخرج أو رمز خروج.
    _run_log = run_log_lib.RunLog("run", out_dir=runs_dir)
    try:
        # مدخلات نقاط التفتيش (جولة v0.1.41 — بند 6): تُحفظ
        # مع كل خطوة مكتملة ليستعيدها الاستئناف لاحقًا.
        _cp_inputs = {"story": story, "project": project,
                      "backend": backend, "out_path": out_path,
                      "watermark": watermark_on, "grade": grade,
                      "cards_dir": cards_dir, "lang": lang,
                      "allow_fallback": allow_fallback,
                      "voice": voice_engine, "voice_model": _run_model,
                      "run_dir": run_dir}
        # 1) السيناريو عبر OmniRoute (مع بديل موثق عند الفشل)
        with _run_log.stage("script"):
            if (_resume_plan is not None
                    and run_resume.should_skip("script", _resume_plan)):
                _script_result = run_resume.load_script_result(run_dir)
                title = _script_result["title"]
                log["steps"]["script"] = {"status": "skipped",
                                          "resumed": True}
                print("تخطَّت خطوة السيناريو (مكتملة من قبل)")
            else:
                # ذاكرة مراحل (جولة الأنماط W5a): مدخلات مطابقة
                # حرفيًا تعيد السيناريو المخزّن بلا استدعاء LLM؛
                # وأي فشل في الذاكرة يرجع للمسار العادي بصمت.
                _script_inputs = {
                    "story": story,
                    "lang": lang,
                    "model": cfg["omniroute"].get("model"),
                    "fallback_model": cfg["omniroute"].get(
                        "fallback_model"),
                    "allow_fallback": allow_fallback,
                    "prompt": SCRIPT_PROMPT.format(
                        story=STORY_TEXTS.get(story, story))}
                _cached_path = None
                try:
                    _cached_path = stage_cache_lib.StageCache().lookup(
                        "script", _script_inputs)
                except Exception:
                    _cached_path = None
                if _cached_path:
                    try:
                        with open(_cached_path, encoding="utf-8") as _sf:
                            result = json.load(_sf)
                        if (not isinstance(result, dict)
                                or not result.get("title")):
                            raise ValueError("سيناريو مخزّن غير صالح")
                        step = {"source": "stage-cache",
                                "status": "cached"}
                        with open(os.path.join(
                                run_dir, "script-ai.json"),
                                "w", encoding="utf-8") as _sf:
                            json.dump(result, _sf, ensure_ascii=False,
                                      indent=2, allow_nan=False)
                        print("استُخدم السيناريو المخزّن (ذاكرة المراحل)")
                    except Exception:
                        _cached_path = None
                if not _cached_path:
                    result, step = cmd_script(
                        cfg, story, allow_fallback, run_dir, lang=lang)
                    # يُخزَّن السيناريو الحقيقي فقط (لا البديل):
                    # بديل OpenMontage قد يخفي فشل LLM لاحقًا.
                    if (result is not None
                            and result.get("source") == "omniroute"):
                        try:
                            stage_cache_lib.StageCache().store(
                                "script", _script_inputs,
                                os.path.join(run_dir, "script-ai.json"))
                        except Exception:
                            pass
                log["steps"]["script"] = step
                if result is None:
                    raise RuntimeError("توقف خط الإنتاج: فشل توليد "
                                       "السيناريو وبلا بديل مسموح")
                title = result["title"]
                run_record.save_checkpoint(
                    _record_path, "script", inputs=_cp_inputs,
                    outputs={"title": title,
                             "script_file": "script-ai.json"})
        # 2) الإنتاج: تجهيز أصول OpenMontage
        t0 = time.time()
        with _run_log.stage("produce"):
            if (_resume_plan is not None
                    and run_resume.should_skip("produce", _resume_plan)):
                with open(os.path.join(run_dir, "manifest.json"),
                          encoding="utf-8") as _mf:
                    manifest = json.load(_mf)
                log["steps"]["produce"] = {"status": "skipped",
                                           "resumed": True,
                                           "images": len(manifest["images"]),
                                           "phrases": len(manifest["phrases"])}
                print("تخطَّت خطوة الإنتاج (مكتملة من قبل)")
            else:
                manifest = cmd_produce(cfg, project, run_dir)
                log["steps"]["produce"] = {"status": "ok",
                                           "seconds": round(time.time() - t0, 1),
                                           "images": len(manifest["images"]),
                                           "phrases": len(manifest["phrases"])}
                run_record.save_checkpoint(
                    _record_path, "produce", inputs=_cp_inputs,
                    outputs={"manifest_file": "manifest.json",
                             "images": len(manifest["images"]),
                             "phrases": len(manifest["phrases"])})
        # 3) التجميع والتصدير (Concat افتراضيًا، أو headless-editor أو MLT
        #    أو OpenReel) ثم شعار الصفحة وبطاقات الاقتباس الختامية
        #    (داخل assemble).
        t0 = time.time()
        with _run_log.stage("assemble"):
            if backend == "headless":
                video_out, secs = cmd_assemble_headless(
                    cfg, run_dir, title, out_path, watermark_on, cards_dir,
                    grade)
            elif backend == "mlt":
                video_out, secs = cmd_assemble_mlt(
                    cfg, run_dir, title, out_path, watermark_on, cards_dir,
                    grade)
            elif backend == "openreel":
                video_out, secs = cmd_assemble_openreel(
                    cfg, run_dir, title, out_path, watermark_on, cards_dir,
                    grade)
            else:
                video_out, secs = cmd_assemble(cfg, run_dir, title,
                                               out_path, watermark_on,
                                               cards_dir, grade)
            log["steps"]["assemble"] = {"status": "ok", "seconds": secs,
                                        "backend": backend,
                                        "output": video_out}
        # تسجيل الفيديو في ذاكرة المراحل (جولة الأنماط W5a):
        # تسجيل بلا نسخ وبلا إصابة تخطٍّ للتجميع في هذه الجولة؛
        # وأي فشل هنا لا يمسّ الفيديو المنتج.
        try:
            stage_cache_lib.StageCache().record(
                "video",
                {"title": title,
                 "manifest_hash": stage_cache_lib.hash_file(
                     os.path.join(run_dir, "manifest.json")),
                 "backend": backend, "grade": grade,
                 "watermark": watermark_on},
                video_out)
        except Exception:
            pass
        log["status"] = "done"
        print(i18n_lib.t("run_done", lang, video_out))
        run_record.finish_record(_record_path, "done",
                                 outputs=[video_out])
    except Exception as e:
        from lib import errors as errors_lib
        log["status"] = "failed"
        # ج13: نص مفكوك من مجموعات الاستثناءات (TaskGroup) —
        # وإلا سجّل السجل «sub-exception» بلا السبب.
        log["error"] = errors_lib.flatten_error_text(e)
        run_record.finish_record(_record_path, "failed", error=e)
        # المرحلة الفاشلة سجّلت الاستثناء نفسه أصلًا (عبر
        # stage()) — لا يُسجَّل مرة ثانية؛ والتسجيل هنا فقط
        # لخطأ وقع خارج أي مرحلة.
        if not _run_log.errors:
            _run_log.record_error(e, context="run")
        _run_log.finish("failed")
        _print_translated("فشل خط الإنتاج", e, "run", lang)
        write_log(run_dir, log)
        return _emit_err(
            out, "%s: %s" % (i18n_lib.translate_prefix(
                "فشل خط الإنتاج", lang),
                errors_lib.flatten_error_text(e)),
            hint="سجل التشغيل: %s" % os.path.join(
                runs_dir, "run-log-%s.json" % _run_log.correlation_id),
            code=1, human=False)
    _run_log.finish("ok", output={"video": video_out})
    write_log(run_dir, log)
    return _emit_ok(out, {"run_id": run_id, "video": video_out,
                          "run_dir": run_dir,
                          "run_log": os.path.join(
                              runs_dir, "run-log-%s.json"
                              % _run_log.correlation_id),
                          "story": story, "project": project,
                          "backend": backend})


# ------------------------------------------------------------------ quick
_QUICK_PROMPT_AR = (
    "اكتب قصة قصيرة بعنوان «{title}» بصيغة الاستوديو: هوك صادم من "
    "جملة واحدة يخفي النهاية، ثم القصة في 3–4 جمل قصيرة (الجسم كله "
    "≤ 250 حرفًا — الفيديو الكامل 50–60 ثانية فقط)، قرار أخلاقي "
    "واحد ثم انقلاب أو عوض، ثم عبرة من سطر واحد تُستنتج من الأحداث "
    "لا تُلَقَّن، ثم سؤال ختامي محيّر. أرجعها بهذا الشكل بالضبط:\n"
    "هوك: <جملة واحدة>\n"
    "القصة: <نص القصة>\n"
    "العبرة: <سطر واحد>\n"
    "سؤال: <سؤال ختامي>")
_QUICK_PROMPT_EN = (
    "Write a short story titled \"{title}\" in the studio format: a "
    "shocking one-sentence hook that hides the ending, then the story "
    "in 3-4 short sentences (the story body between 450 and 600 "
    "characters — the whole video is only 50-60 seconds), one moral "
    "decision, "
    "then a twist or a reward, then a one-line moral drawn from the "
    "events, then a puzzling closing question. Return it in exactly "
    "this shape:\n"
    "HOOK: <one sentence>\n"
    "STORY: <the story text>\n"
    "MORAL: <one line>\n"
    "QUESTION: <closing question>")
_QUICK_LABELS = {
    "hook": ("هوك", "hook"),
    "body": ("القصة", "story"),
    "moral": ("العبرة", "moral"),
    "question": ("سؤال", "question"),
}
_QUICK_DEFAULT_QUESTION = {
    "ar": "لو كنت مكانه، كنت هتعمل إيه؟",
    "en": "What would you do if you were in their place?",
}


def _parse_quick_story(text, lang="ar"):
    """قسّم نص قصة مولّدة إلى {hook, body, moral, question}.

    يقبل الصيغة الموسومة (هوك:/القصة:/العبرة:/سؤال: أو
    HOOK:/STORY:/MORAL:/QUESTION:)؛ وبلاها يشتق الأجزاء من الجمل:
    الأولى هوك، والأخيرة سؤال إن انتهت بعلامة استفهام، وما قبلها
    عبرة، والوسط جسم القصة. يرفع ValueError عند نص بلا جمل صالحة."""
    import re
    lang = i18n_lib.normalize_lang(lang)
    text = (text or "").strip()
    if not text:
        raise ValueError("نص القصة المولّدة فارغ")
    parts = {}
    current = None
    rest_lines = []
    for line in text.splitlines():
        m = re.match(r"^\s*([^:：]{1,20})\s*[:：]\s*(.*)$", line.strip())
        label = None
        if m:
            head = m.group(1).strip().lower()
            for key, names in _QUICK_LABELS.items():
                if head in [n.lower() for n in names]:
                    label = key
                    break
        if label:
            current = label
            parts[current] = m.group(2).strip()
        elif current:
            parts[current] = (parts[current] + " " + line.strip()).strip()
        else:
            rest_lines.append(line.strip())
    if parts.get("hook") or parts.get("moral") or parts.get("question"):
        body = parts.get("body") or " ".join(
            l for l in rest_lines if l)
        hook = parts.get("hook") or ""
        moral = parts.get("moral") or ""
        question = parts.get("question") or ""
        if not hook or not body or not moral:
            raise ValueError("القصة المولّدة ناقصة الأجزاء (هوك/جسم/عبرة)")
        if not question:
            question = _QUICK_DEFAULT_QUESTION[lang]
        return {"hook": hook.strip(), "body": body.strip(),
                "moral": moral.strip(), "question": question.strip()}
    sentences = [s.strip() for s in
                 long_narration.split_sentences(text) if s.strip()]
    if len(sentences) < 3:
        raise ValueError("القصة المولّدة أقصر من أن تُقسَّم (هوك/جسم/عبرة)")
    hook = sentences[0]
    if sentences[-1].rstrip().endswith(("?", "؟")):
        question = sentences[-1]
        moral = sentences[-2]
        body = " ".join(sentences[1:-2])
    else:
        question = _QUICK_DEFAULT_QUESTION[lang]
        moral = sentences[-1]
        body = " ".join(sentences[1:-1])
    if not body:
        raise ValueError("القصة المولّدة بلا جسم بعد الهوك والعبرة")
    return {"hook": hook, "body": body, "moral": moral,
            "question": question}


def _quick_template_story(title, lang="ar"):
    """قصة مدمجة من القوالب (رجوع بلا LLM): قالب honesty_charity
    ببطل هو العنوان نفسه وموقف عام يختبر الأمانة — هوك جملة واحدة
    + عبرة + سؤال ختامي من القالب نفسه."""
    lang = i18n_lib.normalize_lang(lang)
    situation = ("faced a moment that tested his honesty"
                 if lang == "en"
                 else "واجه موقفًا يختبر أمانته")
    outline = story_templates_lib.build_scene_outline(
        "honesty_charity", title, hero=title, situation=situation,
        clips=5, lang=lang)
    scenes = outline["scenes"]
    story = {"hook": scenes[0]["prompt"],
             "body": " ".join(s["prompt"] for s in scenes[1:-1]),
             "moral": scenes[-1]["prompt"],
             "question": outline["closing_question"],
             "source": "template:honesty_charity"}
    return story


def _quick_llm_story(cfg, title, lang="ar"):
    """ولّد قصة quick عبر LLM بالموجّه حسب اللغة (W4). يرفع
    OmniRouteError عند فشل كل المزودين، وValueError عند نص ناقص."""
    lang = i18n_lib.normalize_lang(lang)
    prompt = (_QUICK_PROMPT_EN if lang == "en" else _QUICK_PROMPT_AR
              ).format(title=title)
    system = omniroute_client.load_system_prompt(lang)
    text, _via, _model = _llm_chat(cfg, prompt, max_tokens=800,
                                   temperature=0.7, system=system)
    story = _parse_quick_story(text, lang)
    story["source"] = "omniroute"
    return story


_QUICK_CHAPTER_MAX_SECONDS = 40.0


def _fit_quick_chapter(story, chapter_text, chapter_info, narr_dir,
                       voice_engine, model_path, lang):
    """قصّر فصل quick لميزانية 40 ثانية (الفيديو الكامل 50–60 ثانية).

    المقدمة (الهوك) ~13ث والخاتمة (السؤال) ~7ث ثابتتان تقريبًا،
    فيبقى للفصل (جسم + عبرة) 40ث. إن تجاوزت مدته المقاسة الحد،
    تُحذف جمل الجسم الأخيرة واحدة تلو الأخرى ويُعاد تركيب الفصل
    (العبرة والهوك والسؤال بلا مساس أبدًا) حتى يدخل في الميزانية
    أو يبقى جملة واحدة. يرجع (chapter_text, chapter_info) —
    وقد يكونان الأصلين بلا تغيير.
    """
    if chapter_info["duration"] <= _QUICK_CHAPTER_MAX_SECONDS:
        return chapter_text, chapter_info
    sentences = [s for s in long_narration.split_sentences(story["body"])
                 if s.strip()]
    trimmed = list(sentences)
    info = chapter_info
    text = chapter_text
    while (len(trimmed) > 1
           and info["duration"] > _QUICK_CHAPTER_MAX_SECONDS):
        trimmed = trimmed[:-1]
        text = (" ".join(trimmed) + " " + story["moral"]).strip()
        info = long_narration.synthesize_long(
            text, os.path.join(narr_dir, "chapter.wav"),
            voice=voice_engine, model=model_path, lang=lang)
    if info["duration"] > _QUICK_CHAPTER_MAX_SECONDS:
        print("تحذير: فصل quick ما زال %.1f ثانية بعد التقليص "
              "(الميزانية %.0f) — الفيديو الكامل قد يتجاوز 60 ثانية"
              % (info["duration"], _QUICK_CHAPTER_MAX_SECONDS))
    else:
        print("قُصّر فصل quick من %.1f إلى %.1f ثانية ليبقى الفيديو "
              "الكامل ضمن 50–60 ثانية"
              % (chapter_info["duration"], info["duration"]))
    return text, info


def _guard_total_duration(total_seconds, allow_long=False):
    """حارس الطول بعد الصوت (ai-shorts §6.4): يستدعي
    `guard_duration` من lib/check.py — يعرّفه عامل آخر في
    جولة الأنماط نفسها — بالاسم والتوقيع المتفق عليهما
    بالضبط: `guard_duration(total_seconds, limit=60.0,
    allow_long=False)`. يرفع خطأً عربيًا واضحًا عند تجاوز
    60 ثانية إلا بإذن صريح (`--allow-long`). غياب الحارس
    نفسه خطأ صريح لا تخطٍّ صامت — فلا يُنتج فيديو فوق الحد
    بلا حارس طول."""
    try:
        from lib.check import guard_duration
    except (ImportError, AttributeError) as e:
        raise RuntimeError(
            "حارس الطول غير متاح بعد: الدالة guard_duration في "
            "lib/check.py لم تُعرَّف بعد (واجهة مطلوبة من عامل "
            "آخر في جولة الأنماط) — لا يمكن إكمال quick بلا "
            "حارس طول") from e
    return guard_duration(total_seconds, limit=60.0,
                          allow_long=allow_long)


def cmd_quick(cfg, title, lang="ar", voice=None, out_path=None,
              dry_run=False, allow_fallback=False, publish=False,
              allow_long=False):
    """أمر واحد `quick`: عنوان ← فيديو قصة قصيرة كامل بلا أسئلة.

    LLM بالموجّه حسب اللغة (أو قالب مدمج مع --allow-fallback عند
    غياب LLM — نفس دلالة allow_fallback في cmd_run)؛ سرد Piper
    (رجل، باللغة المطلوبة) + صور ثابتة مولّدة محليًا بحركة Ken Burns
    خفيفة عبر build_fast_draft (بلا انتظار GPU) + تجميع + شعار
    الصفحة؛ والكتابة أسفل الصورة فقط (مسار build_project نفسه)؛
    وبلا موسيقى أبدًا؛ وبلا نشر تلقائي — النشر فقط مع --publish
    الصريح. مع lang="en" يُكتب أيضًا ملف ASS لاتيني جانبي.
    الترتيب (ai-shorts §6.4): الصوت أولًا لمعرفة الطول قبل
    إنفاق أي حصة صور، ثم حارس الطول (إيقاف فوق 60 ثانية إلا
    مع --allow-long)، ثم الصور، ثم الريندر.
    يرجع 0 عند النجاح، و1 عند فشل الإنتاج، و2 عند وسائط غير صالحة.
    """
    lang = i18n_lib.normalize_lang(lang)
    title = (title or "").strip()
    if not title:
        print("عنوان القصة مطلوب: qisas quick \"عنوان القصة\"")
        return 2
    try:
        engine, model_path = _resolve_voice_arg(voice)
    except ValueError as e:
        print(str(e))
        return 2
    voice_engine = engine or _default_voice(cfg)
    runs_dir = expand(cfg["paths"]["runs_dir"])
    videos_dir = expand(cfg["paths"]["videos_dir"])
    out = expand(out_path) if out_path else os.path.join(
        videos_dir, "quick-%s.mp4" % time.strftime("%Y%m%d-%H%M%S"))
    if dry_run:
        print("== خطة quick (وضع تجريبي — لن يُنتج شيء) ==")
        print("العنوان: %s" % title)
        print("اللغة: %s" % lang)
        print("الصوت: %s%s" % (voice_engine,
                               " (%s)" % model_path if model_path else ""))
        print("الحركة: still (صور ثابتة بلا تحرك — إلغاء التحرك "
              "2026-12-17)")
        print("المخرج: %s" % out)
        print("السيناريو: LLM بالموجّه (%s)%s"
              % (lang,
                 " مع رجوع لقالب مدمج عند الفشل"
                 if allow_fallback else " — بلا رجوع عند الفشل"))
        print("النشر: %s" % ("مطلوب بعد الإنتاج (--publish)"
                             if publish
                             else "لا — لاحق بأمر publish الصريح"))
        print("حارس الطول: %s"
              % ("مسموح بتجاوز 60 ثانية (--allow-long)"
                 if allow_long
                 else "إيقاف فوق 60 ثانية إلا مع --allow-long"))
        if lang == "en":
            print(EN_VOICE_LICENSE_NOTE)
        return 0
    run_id, run_dir = new_run(runs_dir, "quick")
    log = {"run": run_id, "cmd": "quick", "title": title, "lang": lang,
           "voice": voice_engine, "voice_model": model_path,
           "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": {}}
    try:
        try:
            story = _quick_llm_story(cfg, title, lang)
        except (omniroute_client.OmniRouteError, ValueError) as e:
            print("فشل توليد القصة عبر LLM: %s" % e)
            if not allow_fallback:
                raise RuntimeError(
                    "توقف quick: فشل توليد القصة وبلا بديل مسموح "
                    "(استخدم --allow-fallback لقالب مدمج)")
            story = _quick_template_story(title, lang)
            print("استُخدمت القصة المدمجة من القوالب: %s"
                  % story["hook"])
        log["steps"]["story"] = {"status": "ok",
                                 "source": story["source"],
                                 "hook": story["hook"]}
        print("الهوك: %s" % story["hook"])
        width = int(cfg["video"]["width"])
        height = int(cfg["video"]["height"])
        # الصوت أولًا (ai-shorts §6.4 + AGENTS.md §8): يُعرف
        # الطول قبل إنفاق أي حصة صور؛ والصور بعد الحارس فقط.
        narr_dir = os.path.join(run_dir, "narration")
        os.makedirs(narr_dir, exist_ok=True)
        intro_info = long_narration.synthesize_long(
            story["hook"], os.path.join(narr_dir, "intro.wav"),
            voice=voice_engine, model=model_path, lang=lang)
        chapter_text = (story["body"] + " " + story["moral"]).strip()
        chapter_info = long_narration.synthesize_long(
            chapter_text, os.path.join(narr_dir, "chapter.wav"),
            voice=voice_engine, model=model_path, lang=lang)
        chapter_text, chapter_info = _fit_quick_chapter(
            story, chapter_text, chapter_info, narr_dir,
            voice_engine, model_path, lang)
        outro_info = long_narration.synthesize_long(
            story["question"], os.path.join(narr_dir, "outro.wav"),
            voice=voice_engine, model=model_path, lang=lang)
        total_seconds = (intro_info["duration"]
                         + chapter_info["duration"]
                         + outro_info["duration"])
        print("الطول الكلي من الصوت: %.1f ثانية" % total_seconds)
        _guard_total_duration(total_seconds, allow_long=allow_long)
        images = []
        for i, hue in enumerate(("gold", "earth", "green")):
            img_path = os.path.join(run_dir, "scene-%d.jpg" % (i + 1))
            demo.make_scene_image(img_path, width, height,
                                  hue=hue, seed=7 + i)
            images.append(img_path)
        chapter = long_video.chapter_from_text(
            title, chapter_text, chapter_info, images,
            moral=story["moral"])
        spec = {"title": title, "hook": story["hook"],
                "intro": {"text": story["hook"],
                          "narration": intro_info["output"],
                          "duration": intro_info["duration"]},
                "outro": {"text": story["question"],
                          "narration": outro_info["output"],
                          "duration": outro_info["duration"]},
                "chapters": [chapter],
                "width": width, "height": height,
                "fps": int(cfg["video"]["fps"])}
        # المحرر المضبوط في الإعدادات يُمرَّر صراحةً (بلا افتراضي
        # — DEFAULT_HEADLESS_EDITOR ‏None): عند غيابه يرفع
        # build_fast_draft خطأه الواضح بدل ريندر بمسار ميت.
        # الوصول الآمن: اختبارات cmd_quick تبني cfg بلا headless.
        _quick_editor = (cfg.get("headless") or {}).get("editor")
        result = long_video.build_fast_draft(
            spec, out, voice=voice_engine, work_dir=run_dir,
            editor_path=expand(_quick_editor) if _quick_editor else None)
        video = _finish_video(result["output"], True, None)
        log["steps"]["video"] = {"status": "ok", "output": video,
                                 "duration": result["duration"]}
        print("اكتمل quick: %s (%.1f ثانية)"
              % (video, result["duration"]))
        ass_path = None
        if lang == "en":
            try:
                with open(result["report"]["project_json"],
                          encoding="utf-8") as f:
                    project = json.load(f)
            except (OSError, ValueError) as e:
                print("تحذير: تعذّرت قراءة مشروع quick للكابشن (%s) — "
                      "الفيديو سليم" % e)
                project = None
            if project is not None:
                ass_path = _write_latin_ass_from_project(
                    project,
                    os.path.splitext(video)[0] + "-captions-en.ass")
                if ass_path:
                    log["captions_ass"] = ass_path
                    print("كابشن لاتيني (LTR): %s" % ass_path)
        story_record = dict(story)
        story_record.update({"lang": lang, "voice": voice_engine,
                             "output": video, "duration": result["duration"],
                             "captions_ass": ass_path})
        with open(os.path.join(run_dir, "quick-story.json"), "w",
                  encoding="utf-8") as f:
            json.dump(story_record, f, ensure_ascii=False, indent=2, allow_nan=False)
        log["status"] = "done"
        log["output"] = video
        log["duration"] = result["duration"]
        if publish:
            caption = "%s\n\n%s\n\n%s" % (story["hook"], story["moral"],
                                         story["question"])
            rc = cmd_publish(cfg, video, title, caption, lang=lang)
            log["publish_rc"] = rc
            write_log(run_dir, log)
            return rc
        print("النشر: لم يُنشر — انشر لاحقًا بأمر publish الصريح")
        write_log(run_dir, log)
        return 0
    except Exception as e:
        log["status"] = "failed"
        log["error"] = str(e)
        _print_translated("فشل quick", e, "quick", lang)
        write_log(run_dir, log)
        return 1


# ---------------------------------------------------------------- doctor
def cmd_check(cfg, video, long_mode=False, cut_mode=False,
              as_json=False, captions_dir=None, avatar_image=None,
              aspect_policy="native", caption_qc=True, out=None,
              quick=False, use_cache=True, samples=False):
    """فحص جودة فيديو قبل النشر (تقرير عربي PASS/FAIL).

    يرجع 0 إن نجحت كل الفحوصات، و1 عند أي فشل (أو تعذر القراءة).
    مع --cut تُفحص المدة بنطاق الشورت المقطوع (60–100ث) بدل
    نطاق العمودي اليومي (50–60ث).
    مع --captions يُدقَّق أيضًا تشكيل الكابشنات العربية في
    ملفات ASS بالمجلد (حروف متصلة، RTL، بلا U+FFFD).
    مع --avatar-image تُقارن نسبة أبعاد الفيديو بنسبة صورة
    الأفاتار (تحذير فقط — لا أثر في كود الخروج).
    --quick: الفحوصات الست الأساسية كاملة مع تخطي الاستشاري
    المكلف. الكاش مفعَّل افتراضيًا (بصمة ملف خارج المستودع)
    و--no-cache يعطّله. --samples: عيّنة سلوكية بعد الحكم
    فقط — بلا الراية الفحص قراءة فقط لا يكتب أي ملف.
    """
    # وضع JSON (المرحلة 1): `out` يحمل الوضع من راية الجذر؛
    # و`as_json` القديم يبني Output بنفسه لتوافق الاستدعاءات
    # المباشرة بلا `out`.
    if out is None and as_json:
        from lib import cli_output as _cli_output
        out = _cli_output.Output(json_mode=True)
    _json = out is not None and out.json_mode
    try:
        # --no-cache الصريح يغلب تفعيل quick الضمني للكاش
        # في lib.check — عبر متغير تعطيل الكاش نفسه مؤقتًا.
        _old_no_cache = os.environ.get("QISAS_NO_CHECK_CACHE")
        if not use_cache:
            os.environ["QISAS_NO_CHECK_CACHE"] = "1"
        try:
            result = check_lib.run_checks(
                expand(video), long_mode=long_mode,
                cut_mode=cut_mode, use_cache=use_cache,
                quick=quick, progress=True, json_mode=_json)
        finally:
            if not use_cache:
                if _old_no_cache is None:
                    os.environ.pop("QISAS_NO_CHECK_CACHE", None)
                else:
                    os.environ["QISAS_NO_CHECK_CACHE"] = _old_no_cache
    except check_lib.CheckError as e:
        if _json:
            return _emit_err(out, "تعذر فحص الفيديو: %s" % e,
                             hint="تأكد أن الملف فيديو صالح قابل "
                                  "للقراءة",
                             code=1)
        _print_translated("تعذر فحص الفيديو", e, "check")
        return 1
    if avatar_image:
        try:
            aspect = check_lib.check_avatar_aspect(
                expand(video), expand(avatar_image),
                policy=aspect_policy)
        except check_lib.CheckError as e:
            aspect = {"level": "warn", "detail": str(e)}
        result["avatar_aspect"] = aspect
        if aspect["level"] == "warn" and not _json:
            print("تحذير — نسبة أبعاد الأفاتار: %s"
                  % aspect["detail"])
    # بيان المصدر (جولة v0.1.37): legacy تحذير فقط، لا فشل أبدًا؛
    # فيديو جديد بلا بيان (أو بيان مشوَّه) فشل.
    manifest_status, manifest_issues = manifest_lib.verify_manifest(
        expand(video))
    if not _json:
        if manifest_status == "ok":
            print("بيان المصدر: سليم (البصمة مطابقة)")
        elif manifest_status in ("legacy", "mismatch"):
            print("تحذير — بيان المصدر: %s" % manifest_issues[0])
        else:
            print("بيان المصدر: %s" % "; ".join(manifest_issues))
    manifest_ok = manifest_status in ("ok", "legacy", "mismatch")
    # تأكيدات التغطية/الحدود (جولة v0.1.37 — مقترح tinker رقم 3):
    # تُشغَّل فقط عند وجود بيان فيه مشاهد موقَّتة، وتُلحق
    # بالتقرير قبل طباعته.
    manifest_data = (manifest_lib.load_manifest(expand(video))
                     if manifest_status in ("ok", "mismatch") else None)
    if manifest_data:
        try:
            extra = coverage_lib.extra_checks(expand(video),
                                              manifest_data)
            result["checks"].extend(extra)
            result["passed"] = all(c["ok"] for c in result["checks"])
        except Exception as e:
            if not _json:
                print("تحذير: تعذرت تأكيدات التغطية (%s)" % e)
    # بوابة السرد (جولة الأنماط — مسح #2): تُلحق كفحص إضافي
    # مثل تأكيدات التغطية تمامًا؛ بلا WAV شقيق تُتخطى بصمت.
    try:
        narration_check = narration_gate_lib.check_narration_gate(
            expand(video))
        if narration_check is not None:
            result["checks"].append(narration_check)
            result["passed"] = all(c["ok"]
                                   for c in result["checks"])
    except Exception as e:
        if not _json:
            print("تحذير: تعذرت بوابة السرد (%s)" % e)
    # بوابة بنية الكابشن (جولة التكييف الشامل — نمط Y2A-Auto):
    # ملف كابشن شقيق (.ass/.srt) يُفحص خطه الزمني قبل النشر؛
    # بلا ملف تُتخطى بصمت، والتعطيل صريح بـ --no-caption-qc.
    try:
        from lib import caption_timeline_qc as _cap_qc
        _gate = _cap_qc.gate_check(expand(video),
                                   captions_dir=captions_dir,
                                   enabled=caption_qc)
        if _gate is not None:
            result["checks"].append(
                {"name": _gate["name"], "ok": _gate["ok"],
                 "detail": _gate["detail"]})
            result["passed"] = all(c["ok"]
                                   for c in result["checks"])
    except Exception as e:
        if not _json:
            print("تحذير: تعذرت بوابة بنية الكابشن (%s)" % e)
    # عيّنة سلوكية (جولة v0.1.37 — مقترح tinker رقم 6): 3 لقطات
    # + معاينة 3 ثوانٍ في runs/samples/<اسم الفيديو>/ — للمراجعة
    # البصرية السريعة بلا فتح الفيديو كاملًا. تحسينات UX
    # 2026-12-14: لا تُستخرج إلا بـ--samples صراحة وبعد طباعة
    # الحكم (الفحص الافتراضي قراءة فقط)؛ وفي --json تُتخطى.
    def _samples_after_verdict():
        if not samples or _json:
            return
        try:
            _samples_dir = os.path.join(
                expand(cfg["paths"]["runs_dir"]), "samples",
                os.path.splitext(os.path.basename(expand(video)))[0])
            _sample = check_lib.sample_video(expand(video),
                                             _samples_dir)
            print("عيّنة سلوكية: %s" % _samples_dir)
            for _frame in _sample["frames"]:
                print("  لقطة: %s" % _frame)
            print("  معاينة 3ث: %s" % _sample["preview"])
        except Exception as e:
            print("تحذير: تعذرت العيّنة السلوكية (%s)" % e)
    if _json:
        # وثيقة واحدة مدمجة (المرحلة 1): الفحص + الكابشنات +
        # البيان — بلا وثيقة ثانية وبلا نتيجة خام بلا غلاف.
        # الفحص الذي جرى (حتى الفاشل) وثيقة نتيجة `ok` صريحة
        # مع البيانات؛ أما تعذّر الفحص أصلًا فخطأ (أعلاه).
        _failed = [c for c in result.get("checks", [])
                   if not c.get("ok")]
        _hint = None
        if _failed:
            _hint = (_failed[0].get("detail")
                     or _failed[0].get("name"))
        if not _hint and manifest_issues:
            _hint = manifest_issues[0]
        if not _hint:
            _hint = "راجع الفحوصات الفاشلة في checks"
        _ok = bool(result["passed"] and manifest_ok)
        doc = {"ok": _ok,
               "exitCode": 0 if _ok else 1,
               "video": expand(video),
               "passed": _ok,
               "checks": result.get("checks", []),
               "cached": bool(result.get("cached")),
               "quick": bool(result.get("quick")),
               "avatar_aspect": result.get("avatar_aspect"),
               "manifest": {"status": manifest_status,
                            "issues": list(manifest_issues)},
               "captions": None}
        if not _ok:
            doc["hint"] = _hint
        if captions_dir:
            try:
                ass_result = ass_shaping_lib.audit_ass_dir(captions_dir)
            except FileNotFoundError as e:
                doc["captions"] = {"ok": False, "error": str(e)}
            else:
                doc["captions"] = ass_result
            _ok = bool(_ok and (doc["captions"] or {}).get("ok"))
            doc["ok"] = _ok
            doc["passed"] = _ok
            doc["exitCode"] = 0 if _ok else 1
            if not _ok and "hint" not in doc:
                doc["hint"] = "راجع تدقيق الكابشنات في captions"
        if _ok:
            return _emit_ok(out, doc)
        out.result(doc)
        return 1
    print(check_lib.format_report(result))
    _samples_after_verdict()
    if captions_dir:
        try:
            ass_result = ass_shaping_lib.audit_ass_dir(captions_dir)
        except FileNotFoundError as e:
            print("تعذر تدقيق الكابشنات: %s" % e)
            return 1
        print(ass_shaping_lib.format_report(ass_result))
        return 0 if (result["passed"] and ass_result["ok"]
                     and manifest_ok) else 1
    return 0 if (result["passed"] and manifest_ok) else 1


def cmd_narration_gate(wav, fail_on="bad"):
    """فحص ملف سرد WAV قبل الريندر (بوابة السرد، جولة الأنماط).

    يطبع تقريرًا عربيًا ويرجع 0 إن كان الحكم ok (أو warn مع
    --fail-on bad)، و1 عند الحكم bad (أو warn مع --fail-on warn)،
    و2 عند خيار --fail-on غير صالح.
    """
    if fail_on not in ("bad", "warn"):
        print("قيمة --fail-on غير صالحة: %s (المسموح: bad أو warn)"
              % fail_on)
        return 2
    gate = narration_gate_lib.gate_narration(expand(wav))
    print(narration_gate_lib.format_gate_report(gate))
    if gate["verdict"] == "bad":
        return 1
    if gate["verdict"] == "warn" and fail_on == "warn":
        return 1
    return 0


def cmd_avatar_job(cfg, args):
    """أمر تحقق نحيف لوظيفة أفاتار (جولة v0.1.38 §1+5).

    --validate job.json [--profile NAME]: تحقق + طباعة أعلام
    الملف؛ خروج 0 «وظيفة الأفاتار سليمة» أو 1 + خطأ عربي.
    --template [--scene-type S]: اطبع وظيفة مثال JSON.
    --list-profiles: الملفات الثلاثة + أعلامها.
    """
    if args.list_profiles:
        for name in avatar_profiles_lib.list_profiles():
            profile = avatar_profiles_lib.get_profile(name)
            flags = avatar_profiles_lib.profile_flags(name)
            print("%s (%s، %d GPU): %s"
                  % (name, profile.get("resolution", "?"),
                     profile.get("gpus", 0), " ".join(flags)))
        return 0
    if args.template:
        print(json.dumps(
            avatar_job_lib.job_template(
                scene_type=args.scene_type or "narration"),
            ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    if args.validate:
        try:
            job = avatar_job_lib.load_job(expand(args.validate))
        except avatar_job_lib.AvatarJobError as e:
            print("وظيفة الأفاتار غير سليمة: %s" % e)
            return 1
        profile_name = (args.profile
                        or job["settings"].get("profile")
                        or "t4x2-int8")
        try:
            flags = avatar_profiles_lib.profile_flags(profile_name)
        except avatar_profiles_lib.AvatarProfilesError as e:
            print("وظيفة الأفاتار غير سليمة: %s" % e)
            return 1
        print("وظيفة الأفاتار سليمة")
        print("الملف: %s" % profile_name)
        print("الأعلام: %s" % " ".join(flags))
        return 0
    print("لازم أحد: --validate أو --template أو --list-profiles")
    return 2


def cmd_manifest(cfg, video, title=None, hook=None, story=None):
    """ولّد بيان مصدر لفيديو موجود (جولة v0.1.37).

    مصدر يدوي — لفيديوهات قديمة أو منقولة بلا بيان (مثل عائشة
    ج1 والنجار). البيان المولَّد هنا يوثق ما هو معروف فقط؛
    الحقول غير المعروفة تبقى فارغة بصراحة.
    """
    video = expand(video)
    if not os.path.isfile(video):
        print("ملف الفيديو غير موجود: %s" % video)
        return 1
    try:
        man = manifest_lib.build_manifest(
            video,
            title=title or os.path.splitext(os.path.basename(video))[0],
            hook=hook or "", story=story or "", source="manual")
    except Exception as e:
        print("تعذرت كتابة البيان: %s" % e)
        return 1
    path = manifest_lib.write_manifest(video, man)
    print("بيان المصدر: %s" % path)
    return 0


def cmd_redub(cfg, video, narration, music=None, out_path=None):
    """أعد دبلجة فيديو بسرد جديد من مساراته المنفصلة (جولة Mimvox).

    غلاف رقيق فوق lib/redub.redub — لا منطق هنا: الوحدة ترفض
    الفيديو بلا stems برسالة عربية (RedubError) وتتحقق من الخرج
    بـffprobe. أي RedubError يُطبع ورمز الخروج 1.
    """
    try:
        out = redub_lib.redub(expand(video), expand(narration),
                              music_wav=expand(music) if music else None,
                              out_path=expand(out_path) if out_path else None)
    except redub_lib.RedubError as e:
        print(str(e))
        return 1
    print("الخرج: %s" % out)
    return 0


def cmd_fix_audio(cfg, video, scene_audio=None, out_path=None,
                  denoise=False, loudnorm=False):
    """إصلاح فجوات الصمت في فيديو (ضجيج وردي + صوت المشاهد).

    مع --denoise يزيل ضجيج الخلفية بعده (afftdn)، ومع --loudnorm
    يطبّع الجهارة إلى -16 LUFS بعدهما (loudnorm) — كل مرور
    بملف ناتج خاص به. يرجع 0 إن نجح كل شيء أو كان الفيديو
    سليمًا أصلًا، و1 عند أي فشل.
    """
    try:
        result = fix_audio_lib.fix_silence_gaps(
            expand(video), scene_audio_paths=scene_audio,
            out_path=expand(out_path) if out_path else None)
    except fix_audio_lib.FixAudioError as e:
        print("فشل إصلاح الصوت: %s" % e)
        return 1
    print(fix_audio_lib.format_report(result))
    out = result["output"]
    if denoise:
        try:
            result = fix_audio_lib.denoise_audio(out)
        except fix_audio_lib.FixAudioError as e:
            print("فشل إزالة الضجيج: %s" % e)
            return 1
        print(fix_audio_lib.format_audio_pass_report(result))
        out = result["output"]
    if loudnorm:
        try:
            result = fix_audio_lib.normalize_loudness(out)
        except fix_audio_lib.FixAudioError as e:
            print("فشل تطبيع الجهارة: %s" % e)
            return 1
        print(fix_audio_lib.format_audio_pass_report(result))
        out = result["output"]
    return 0


def cmd_grade(cfg, video, preset, out_path=None, list_presets=False):
    """تدرج لوني على فيديو بـpreset جاهز (lut3d).

    مع --list-presets يطبع الـpresets المتاحة فقط. يرجع 0 عند
    النجاح و1 عند أي فشل.
    """
    if list_presets:
        for p in lut_grade_lib.list_presets():
            print("%s — %s" % (p["name"], p["description"]))
        return 0
    try:
        result = lut_grade_lib.apply_lut(
            expand(video), preset,
            expand(out_path) if out_path else None)
    except lut_grade_lib.LutError as e:
        print("فشل التدرج اللوني: %s" % e)
        return 1
    print(lut_grade_lib.format_report(result))
    return 0


def cmd_srt_ass(cfg, srt_path, ass_path, font_size=52):
    """حوّل ملف SRT إلى ASS بنمط subs/ (نفس الخط والمحاذاة).

    يرجع 0 عند النجاح و1 عند ملف مفقود أو بلا عبارات صالحة.
    """
    try:
        phrases, skipped = whisper_captions.srt_to_ass(
            expand(srt_path), expand(ass_path), font_size=font_size)
    except whisper_captions.WhisperError as e:
        print("فشل تحويل SRT: %s" % e)
        return 1
    print("كُتب %d عبارة في %s" % (len(phrases), expand(ass_path)))
    if skipped:
        print("تُخطّيت %d كتلة (فارغة أو زمن تالف)" % skipped)
    return 0


def cmd_init(cfg, args):
    """معالج الإعداد التفاعلي — يكتب config.yaml.

    بلا أعلام: يسأل المستخدم بالعربية. مع أي علم: يعمل بلا
    تفاعل بالقيم الممررة + الافتراضيات للباقي.
    """
    config_path = expand(args.config) if args.config else os.path.join(
        STUDIO_DIR, "config.yaml")
    flags = {}
    for key, attr in (("page_id", "page_id"),
                      ("channel_id", "channel_id"),
                      ("voice", "voice"),
                      ("morning", "morning"),
                      ("evening", "evening"),
                      ("queue_file", "queue_file"),
                      ("page_name", "page_name"),
                      ("logo_file", "logo_file"),
                      ("payment_number", "payment_number")):
        value = getattr(args, attr, None)
        if value is not None:
            flags[key] = value
    if not flags:
        flags = None
    return init_wizard.run_wizard(cfg, config_path, flags=flags,
                                  force=args.force,
                                  check_only=args.check_only)


def cmd_llm_status(cfg, lang="ar"):
    """حالة مزودي الذكاء: السلسلة المهيأة + التهدئة + عدادات
    اليوم (قراءة فقط — بلا أي استدعاء حي)."""
    cfg_o = cfg.get("omniroute", {}) if isinstance(cfg, dict) else {}
    providers = omniroute_client.providers_from_config(cfg_o)
    runs_dir = expand(cfg["paths"]["runs_dir"])
    state = llm_state.load_state(runs_dir)
    print(i18n_lib.t("llm_chain", lang))
    for i, p in enumerate(providers, 1):
        print("  %d) %s (%s)" % (i, p["model"], p["kind"]))
    for line in llm_state.status_lines(
            state, [p["model"] for p in providers]):
        print(line)
    # توفر Ollama الحي (جولة v0.1.39 — ساق أخيرة محلية): فحص
    # خفيف بلا توليد؛ ولا يرفع أبدًا.
    _ollama_legs = [p for p in providers if p.get("kind") == "ollama"]
    if _ollama_legs:
        _ol = _ollama_legs[0]
        _st = omniroute_client.ollama_status(
            _ol.get("base_url"), _ol.get("model"))
        if _st.get("available"):
            print(i18n_lib.t("llm_ollama_ok", lang, _st.get("model")))
        else:
            print(i18n_lib.t("llm_ollama_down", lang,
                             (_st.get("detail")
                              or i18n_lib.t("llm_ollama_down_default",
                                            lang))))
    return 0


def cmd_debug_config(profile=None, cli_overrides=None):
    """اعرض الإعداد الفعّال ومصدر كل قيمة (قراءة فقط).

    بروفايل غير موجود أو إعداد تالف ← رسالة عربية وخروج 2
    (بلا رجوع صامت لافتراضي يخفي المشكلة).
    """
    try:
        resolved = profiles_lib.resolve(
            profile, studio_root=STUDIO_DIR,
            cli_overrides=cli_overrides or [])
    except profiles_lib.ProfileError as e:
        print(str(e))
        return 2
    print(profiles_lib.format_diagnosis(resolved))
    return 0


def cmd_voice_roster(args, out):
    """voice-roster validate — تحقق قراءة فقط من ملف قائمة أصوات.

    (جولة Mimvox — W2: غلاف رقيق فوق lib/voice_roster؛ لا يغيّر
    أي افتراضي ولا يولّد صوتًا.)
    """
    if args.voice_roster_cmd == "validate":
        from lib import voice_roster as _voice_roster
        try:
            roster = _voice_roster.load_roster(args.file)
            warnings = _voice_roster.validate_roster(roster)
        except _voice_roster.RosterError as e:
            out.result({"ok": False, "error": str(e)},
                       human_lines=["فشل: %s" % e])
            return 1
        lines = ["PASS: قائمة الأصوات صالحة: %s (%d أصوات)"
                 % (args.file, len(roster["voices"]))]
        for voice in roster["voices"]:
            lines.append("- %s (%s — %s)"
                         % (voice["id"], voice["provider"],
                            voice["scope"]))
        lines.extend("تحذير: %s" % w for w in warnings)
        out.result({"ok": True,
                    "voices": [v["id"] for v in roster["voices"]],
                    "warnings": warnings},
                   human_lines=lines)
        return 0
    return 2


def cmd_voice_clone(args, out):
    """voice-clone — تجهيز/فحص استنساخ صوت محليًا (قراءة فقط).

    pack-check: حزمة ref.wav+prompt.txt+consent.txt ببوابة موافقة.
    text-plan: تقطيع نص عند حدود الجمل. sniff: صيغة فعلية من
    البايتات. لا توليف ولا شبكة — التوليف قرار مستقل للمستخدم.
    """
    from lib import voice_clone as _vc
    try:
        if args.voice_clone_cmd == "pack-check":
            report = _vc.check_pack(args.dir)
            lines = ["PASS: حزمة الصوت صالحة: %s (موافقة: %s، "
                     "مقطع %.1fث @%dHz، نص %d حرفًا)"
                     % (args.dir, report["consent"],
                        report["duration_seconds"],
                        report["sample_rate"],
                        report["prompt_chars"])]
            lines.extend("تحذير: %s" % w for w in report["warnings"])
            out.result(report, human_lines=lines)
            return 0
        if args.voice_clone_cmd == "text-plan":
            if args.file:
                with open(args.file, encoding="utf-8") as fh:
                    text = fh.read()
            else:
                text = args.text or ""
            plan = _vc.plan_text(text)
            lines = ["خطة النص: %d قطعة من %d حرفًا"
                     % (plan["chunk_count"], plan["total_chars"])]
            lines.extend("%d. %s" % (i, c) for i, c in
                         enumerate(plan["chunks"], 1))
            lines.extend("تحذير: %s" % w for w in plan["warnings"])
            out.result(plan, human_lines=lines)
            return 0
        if args.voice_clone_cmd == "sniff":
            report = _vc.sniff_format(args.file)
            lines = ["الصيغة الفعلية: %s (الامتداد: %s)"
                     % (report["format"], report["extension"] or "—")]
            if not report["extension_matches"] and \
                    report["format"] != "unknown":
                lines.append("الامتداد لا يطابق المحتوى — الاسم "
                             "الصحيح: %s" % report["suggested_path"])
            out.result(report, human_lines=lines)
            return 0
    except _vc.VoiceCloneError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    except OSError as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_local_ai(args, out):
    """local-ai — أنماط خادم نماذج محلي: فحص/تقدير محلي قراءة فقط.

    estimate/rank/fit/request-check/error-parse/discovery-check/
    config-check/storage/gguf-card/engines/catalog/budget — بلا
    خادم وبلا شبكة وبلا تنزيل نماذج؛ budget خطة اختيار نموذج
    محلي (ومنها مزال الرقابة) لاستخدام شخصي مشروع فقط،
    وتثبيت خادم أو نموذج قرار مستقل للمستخدم.
    """
    from lib import local_ai as _la
    try:
        action = args.local_ai_cmd
        if action == "estimate":
            est = _la.estimate_memory(
                args.params_b, args.quant, args.context,
                layers=args.layers, kv_heads=args.kv_heads,
                head_dim=args.head_dim)
            fit = _la.fit_verdict(est, args.ram_gb, args.vram_gb)
            report = dict(est, fit=fit)
            lines = ["التقدير: %.2fGB إجمالًا (أوزان %.2f + KV %.2f"
                     " + هامش %.2f) — %s"
                     % (est["total_gb"], est["weights_gb"],
                        est["kv_cache_gb"], est["overhead_gb"],
                        fit["note"])]
            lines.extend("افتراض: %s" % a for a in est["assumptions"])
            out.result(report, human_lines=lines)
            return 0
        if action == "rank":
            data = _la.load_json_file(args.file)
            models = data.get("models") if isinstance(data, dict) else data
            report = _la.rank_models(models, args.ram_gb, args.vram_gb,
                                     args.context)
            lines = ["القابلة للتشغيل: %s"
                     % (", ".join(report["runnable"]) or "لا شيء")]
            lines.extend("%s (%sB %s): %.2fGB — %s"
                         % (r["name"], r["params_b"], r["quant"],
                            r["total_gb"], r["verdict"])
                         for r in report["ranked"])
            out.result(report, human_lines=lines)
            return 0
        if action == "fit":
            model = _la.load_json_file(args.file)
            report = _la.check_fit(
                model, need=args.need,
                inputs=[x for x in (args.input or "").split(",") if x],
                outputs=[x for x in (args.output or "").split(",") if x],
                context=args.context)
            lines = ["الحكم: %s لنموذج %s"
                     % (report["verdict"], report["model"])]
            lines.extend("مشكلة: %s" % p for p in report["problems"])
            lines.extend("تحويل أولًا: %s" % c
                         for c in report["conversions"])
            out.result(report, human_lines=lines)
            return 0 if report["verdict"] != "no" else 1
        if action == "request-check":
            payload = _la.load_json_file(args.file)
            report = _la.check_request(args.endpoint, payload)
            lines = ["%s %s — %s" % (report["method"], report["path"],
                     "صالح" if report["ok"] else "غير صالح")]
            lines.extend("مشكلة: %s" % p for p in report["problems"])
            out.result(report, human_lines=lines)
            return 0 if report["ok"] else 1
        if action == "error-parse":
            payload = _la.load_json_file(args.file)
            report = _la.parse_error(payload, args.status,
                                     args.retry_after)
            lines = ["خطأ %s (%s): %s — %s"
                     % (report["status"], report["format"],
                        report["message"] or "بلا رسالة",
                        report["action"])]
            out.result(report, human_lines=lines)
            return 0
        if action == "discovery-check":
            report = _la.check_discovery(_la.load_json_file(args.file))
            lines = ["اكتشاف %s: %d نقطة، قدرات مفعّلة: %s"
                     % (report["version"] or "بلا إصدار",
                        len(report["endpoints"]),
                        ", ".join(report["capabilities_on"]) or "لا شيء")]
            lines.extend("مشكلة: %s" % p for p in report["problems"])
            lines.extend("تحذير: %s" % w for w in report["warnings"])
            out.result(report, human_lines=lines)
            return 0 if report["ok"] else 1
        if action == "config-check":
            report = _la.check_model_config(
                _la.load_config_file(args.file))
            lines = ["إعداد %s (%s): %s"
                     % (report["name"], report["backend"],
                        "صالح" if report["ok"] else "غير صالح")]
            lines.extend("مشكلة: %s" % p for p in report["problems"])
            lines.extend("تحذير: %s" % w for w in report["warnings"])
            out.result(report, human_lines=lines)
            return 0 if report["ok"] else 1
        if action == "gguf-card":
            report = _la.gguf_card(
                ram_gb=args.ram_gb, vram_gb=args.vram_gb,
                context=args.context,
                need_language=args.need_language,
                commercial=args.commercial,
                bypass_platform_rules=args.bypass_platform_rules)
            card = report["card"]
            lines = ["%s — %sB، ترخيص %s، لغات %s، رفض %s"
                     % (card["repo"], card["params_b"],
                        card["license"],
                        ",".join(card["languages"]),
                        card["refusals"]),
                     "الحكم: %s — كوانتيزات قابلة: %s"
                     % (report["verdict"],
                        ", ".join(report["runnable_quants"])
                        or "لا شيء بالعتاد المعلن")]
            lines.extend("%s: ملف %.1fGB + KV %.2f = %.2fGB — %s"
                         % (r["quant"], r["file_gb"], r["kv_gb"],
                            r["total_gb"], r["verdict"])
                         for r in report["quants"])
            lines.extend("تحذير: %s" % w for w in report["warnings"])
            lines.append(report["download"])
            out.result(report, human_lines=lines)
            return 0 if report["verdict"] != "blocked" else 1
        if action == "engines":
            report = _la.engine_plan(
                present=[x for x in (args.present or "").split(",")
                         if x.strip()],
                expose_lan=args.expose_lan, token=args.token)
            lines = ["الحكم: %s" % report["verdict"]]
            lines.extend("%s: منفذ افتراضي %d، %s، مخزن: %s"
                         % (r["engine"], r["default_port"], r["api"],
                            r["model_store"])
                         for r in report["present"])
            lines.extend("خطوة: %s" % s for s in report["steps"])
            lines.extend("تحذير: %s" % w for w in report["warnings"])
            lines.append(report["install"])
            out.result(report, human_lines=lines)
            return 0 if report["verdict"] != "blocked" else 1
        if action == "catalog":
            report = _la.catalog_fit(args.ram_gb, args.vram_gb,
                                     args.modality)
            lines = ["مسارات تناسب العتاد: %s"
                     % (", ".join(report["fits"]) or "لا شيء معلن")]
            lines.extend("%s (%s): RAM≥%d VRAM≥%d — %s. %s"
                         % (r["lane"], r["modality"],
                            r["min_ram_gb"], r["min_vram_gb"],
                            r["verdict"], r["note"])
                         for r in report["lanes"])
            lines.append(report["note"])
            lines.append(report["download"])
            out.result(report, human_lines=lines)
            return 0
        if action == "budget":
            report = _la.local_model_selection_plan(
                args.params_b, ram_gb=args.ram_gb,
                vram_gb=args.vram_gb,
                disk_free_gb=args.disk_free_gb,
                desktop_gb=args.desktop_gb,
                model_name=args.model_name,
                license_name=args.model_license,
                uncensored=args.uncensored,
                lawful_personal_use=args.lawful_personal_use,
                intended_use=args.intended_use)
            model = report["model"]
            lines = [
                "النموذج: %s — %sB%s، الترخيص: %s"
                % (model["name"], model["params_b"],
                   "، مزال الرقابة" if model["uncensored"] else "",
                   model["license"]),
                "الحكم: %s — %s"
                % (report["verdict"], report["note"])]
            if report["budget"]:
                budget = report["budget"]
                lines.append(
                    "ميزانية الذاكرة: %sGB (%s، %s)"
                    % (budget["budget_gb"]
                       if budget["budget_gb"] is not None
                       else "غير معروفة",
                       budget["basis"], budget["device"]))
            if report["quant"]:
                lines.append(
                    "الاختيار: تكميم %s، سياق %d، يحتاج %.2fGB "
                    "ذاكرة، أوزان %.2fGB"
                    % (report["quant"], report["context"],
                       report["needed_gb"], report["weights_gb"]))
            if report["disk_need_gb"] is not None:
                lines.append(
                    "القرص: يحتاج %.2fGB حرًا (الأوزان + 5GB) — %s"
                    % (report["disk_need_gb"],
                       "غير معلن" if report["disk_ok"] is None
                       else "يكفي" if report["disk_ok"]
                       else "لا يكفي"))
            if report["ask_before_download"]:
                lines.append(
                    "تنبيه: الأوزان فوق 20GB — اسأل/راجع صراحة "
                    "قبل أي تنزيل ضخم")
            lines.extend("مشكلة: %s" % p
                         for p in report["problems"])
            lines.append(report["lawful_use_gate"])
            lines.append(report["download"])
            out.result(report, human_lines=lines)
            return 0 if report["verdict"] in ("fits", "slow") else 1
        if action == "storage":
            report = _la.storage_report(_la.load_json_file(args.file))
            lines = ["التخزين الإجمالي: %.2fGB، مفقود: %d"
                     % (report["total_gb"], len(report["missing"]))]
            lines.extend("%s: %.2fGB (خاص %.2f + مشترك %.2f)"
                         % (r["name"], r["total_gb"], r["own_gb"],
                            r["shared_gb"]) for r in report["models"])
            out.result(report, human_lines=lines)
            return 0
    except _la.LocalAIError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    except OSError as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_music_gen(args, out):
    """music-gen — أنماط توليد موسيقى محلي: فحص/تخطيط قراءة فقط.

    card/fit/license/plan/pack-check/paid-gate — بلا تنزيل أوزان
    وبلا توليد؛ النموذج الممسوح أثقل من VM الحالية وترخيصه
    مجتمعي بسقف إيراد، فالبوابات قبل أي استخدام فعلي.
    """
    from lib import music_gen as _mg
    try:
        action = args.music_gen_cmd
        if action == "card":
            report = _mg.model_card()
            lines = ["%s — %s" % (report["id"], report["verdict"]),
                     "الترخيص: %s" % report["license"]]
            lines.extend("%s: %.1fGB — %s"
                         % (n, c["weights_gb"], c["needs"])
                         for n, c in report["configs"].items())
            out.result(report, human_lines=lines)
            return 0
        if action == "fit":
            report = _mg.hardware_fit(args.ram_gb, args.vram_gb,
                                      args.disk_free_gb)
            lines = ["القابلة ظاهريًا: %s"
                     % (", ".join(report["runnable"]) or "لا شيء"),
                     report["note"]]
            lines.extend("%s: %s — %s"
                         % (r["config"], r["verdict"],
                            "؛ ".join(r["problems"]) or "بلا مانع")
                         for r in report["rows"])
            out.result(report, human_lines=lines)
            return 0 if report["runnable"] else 1
        if action == "license":
            report = _mg.license_gate(
                annual_revenue_usd=args.revenue_usd,
                hosted_service=args.hosted_service,
                product_for_others=args.product,
                imitates_singer=args.imitates_singer,
                singer_consent=args.singer_consent)
            lines = ["بوابة الترخيص: %s"
                     % ("تمر" if report["ok"] else "محجوبة")]
            lines.extend("حاجب: %s" % b for b in report["blockers"])
            lines.extend("واجب: %s" % d for d in report["duties"])
            out.result(report, human_lines=lines)
            return 0 if report["ok"] else 1
        if action == "plan":
            report = _mg.plan_background(args.mood, args.seconds,
                                         args.seed)
            lines = ["خطة خلفية %s %dث (مزج %ddB):"
                     % (report["mood"], report["seconds"],
                        report["mix_gain_db"]),
                     report["prompt"], report["score_first"],
                     report["fallback"]]
            out.result(report, human_lines=lines)
            return 0
        if action == "pack-check":
            report = _mg.check_pack(args.dir)
            lines = ["PASS: حزمة طلب صالحة (مصدر %s، وصف %d حرفًا)"
                     % (report["source"], report["prompt_chars"])]
            lines.extend("تحذير: %s" % w for w in report["warnings"])
            out.result(report, human_lines=lines)
            return 0
        if action == "paid-gate":
            report = _mg.paid_plan_gate(args.service, args.amount,
                                        args.approved_amount)
            out.result(report, human_lines=[
                "بوابة المبلغ: %s — %s"
                % (report["service"], report["reason"])])
            return 0
    except _mg.MusicGenError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    except OSError as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2



def cmd_caption_edit(args, out):
    """caption-edit — مفتّش كابشنات على عبارات الاستوديو/SRT.

    فحص وبحث/استبدال وإعادة توقيت وتقسيم ودمج وكلمة-بكلمة
    وتحويل SRT↔JSON فوق lib/caption_edit النقية. بلا --out لا
    كتابة إطلاقًا، ومعه تُكتب نسخة جديدة فقط — الكتابة فوق
    ملف الإدخال نفسه مرفوضة فالأصل يبقى للتراجع.
    """
    from lib import caption_edit as _ce
    import json as _json
    try:
        with open(args.file, encoding="utf-8-sig") as fh:
            raw = fh.read()
        if args.file.lower().endswith(".srt"):
            phrases = _ce.parse_srt(raw)
        else:
            data = _json.loads(raw)
            if isinstance(data, dict):
                data = data.get("phrases")
            if not isinstance(data, list) or not data:
                raise _ce.CaptionEditError(
                    "ملف العبارات يجب أن يكون قائمة JSON غير فارغة "
                    "[{text,start,end}] أو {\"phrases\": [...]}")
            phrases = []
            for i, p in enumerate(data, 1):
                if (not isinstance(p, dict)
                        or not isinstance(p.get("text"), str)
                        or isinstance(p.get("start"), bool)
                        or isinstance(p.get("end"), bool)
                        or type(p.get("start")) not in (int, float)
                        or type(p.get("end")) not in (int, float)):
                    raise _ce.CaptionEditError(
                        "العبارة %d مشوّهة: يلزم text نصي وstart/end "
                        "رقميان" % i)
                phrases.append({"text": p["text"],
                                "start": float(p["start"]),
                                "end": float(p["end"])})
            _ce.validate_phrases(phrases)
        action = args.caption_edit_cmd
        before = len(phrases)
        extra = {}
        if action == "check":
            result = phrases
        elif action == "replace":
            result, extra["replacements"] = _ce.find_replace(
                phrases, args.old, args.new, count=args.count)
        elif action == "retime":
            result = _ce.retime(phrases, shift=args.shift,
                                scale=args.scale, anchor=args.anchor)
        elif action == "split":
            result = _ce.split_phrase(phrases, args.index - 1,
                                      at_word=args.at_word)
        elif action == "merge":
            result = _ce.merge_phrases(phrases, args.index - 1)
        elif action == "words":
            if args.min_word_seconds <= 0:
                raise _ce.CaptionEditError(
                    "أقصر مدة كلمة يجب أن تكون موجبة")
            result = _ce.explode_words(
                phrases, min_word_seconds=args.min_word_seconds)
        elif action == "export":
            result = phrases
        else:  # pragma: no cover — argparse يقيّد الأفعال
            return 2
        report = {"action": action, "phrases_before": before,
                  "phrases_after": len(result),
                  "span_seconds": [result[0]["start"],
                                   result[-1]["end"]],
                  "phrases": result}
        report.update(extra)
        lines = ["%s: %d عبارة ← %d عبارة (%.2f–%.2fث)"
                 % (action, before, len(result),
                    result[0]["start"], result[-1]["end"])]
        if "replacements" in extra:
            lines.append("استبدالات: %d" % extra["replacements"])
        if getattr(args, "out", None):
            if (os.path.realpath(args.out)
                    == os.path.realpath(args.file)):
                raise _ce.CaptionEditError(
                    "الكتابة فوق ملف الإدخال نفسه مرفوضة — "
                    "مرّر --out لملف جديد والأصل يبقى للتراجع")
            if args.out.lower().endswith(".srt"):
                payload = _ce.phrases_to_srt(result)
            else:
                payload = _json.dumps(result, ensure_ascii=False,
                                      indent=2, allow_nan=False) + "\n"
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(payload)
            report["written"] = args.out
            lines.append("كُتبت نسخة جديدة: %s" % args.out)
        elif action == "export":
            report["srt"] = _ce.phrases_to_srt(result)
            lines.append("بلا كتابة — مرّر --out ملف.srt لحفظ SRT "
                         "أو --out ملف.json لحفظ العبارات")
        else:
            lines.append("بلا كتابة — مرّر --out لملف جديد لحفظ "
                         "النتيجة، والأصل لا يُمس")
        out.result(report, human_lines=lines)
        return 0
    except _ce.CaptionEditError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    except (OSError, ValueError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1


def cmd_transcript_edit(args, out):
    """transcript-edit — خطة قص بحذف كلمات من التفريغ، قراءة فقط."""
    from lib import transcript_edit as _te
    import json as _json
    try:
        if args.transcript_edit_cmd == "card":
            out.result(_te.CARD, human_lines=[
                _te.CARD["what"], _te.CARD["pricing"],
                _te.CARD["verdict"]])
            return 0
        with open(args.file, encoding="utf-8") as fh:
            words = _json.load(fh)
        phrases = [x.strip() for x in (args.delete or "").split(";")
                   if x.strip()]
        fillers = _te.DEFAULT_FILLERS if args.fillers else None
        report = _te.plan(words, phrases=phrases, fillers=fillers)
        lines = ["حُذفت %d كلمة من %d — المدة %.1fث ← %.1fث "
                 "(وفّرت %.1fث)" % (report["words_deleted"],
                  report["words_total"],
                  report["duration_before_seconds"],
                  report["duration_after_seconds"],
                  report["saved_seconds"]),
                 "مقاطع إبقاء: %d، مقاطع حذف: %d"
                 % (len(report["keep_segments"]),
                    len(report["cut_segments"])),
                 report["undo"]]
        lines.extend("تنبيه: %s" % w for w in report["warnings"])
        out.result(report, human_lines=lines)
        return 0
    except (_te.TranscriptEditError, OSError, ValueError) as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1


def cmd_video_breakdown(args, out):
    """video-breakdown — تفكيك لقطة بلقطة وخطة إعادة صنع، قراءة فقط."""
    from lib import video_breakdown as _vb
    try:
        action = args.video_breakdown_cmd
        if action == "card":
            evidence = {}
            if args.evidence:
                for part in args.evidence.split(";"):
                    num, _, keys = part.partition(":")
                    evidence[int(num)] = [k.strip() for k in keys.split(",")
                                          if k.strip()]
            report = _vb.card_from_video(args.video, evidence)
            obs, ov = report["observed"], report["overview"]
            lines = ["%s: %.1fث، %d لقطة، متوسط %.2fث/لقطة"
                     % (report["source"], obs["duration_seconds"],
                        obs["shot_count"], obs["avg_shot_seconds"]),
                     "حصص الإنتاج (ثوانٍ): %s"
                     % ov["production_share_seconds"],
                     "يحتاج مراجعة بصرية: %s"
                     % (ov["needs_visual_review"] or "لا شيء"),
                     ov["note"]]
            lines.extend("لقطة %d: %.2f–%.2fث %s (%s)"
                         % (r["n"], r["start"], r["end"], r["kind"],
                            r["confidence"]) for r in report["timeline"])
            out.result(report, human_lines=lines)
            return 0
        if action == "classify":
            keys = [k.strip() for k in (args.evidence or "").split(",")
                    if k.strip()]
            report = _vb.classify_shot(keys)
            out.result(report, human_lines=[
                "الحكم: %s (ثقة %s) — %s"
                % (report["kind"], report["confidence"], report["reason"])])
            return 0
        if action == "remake-plan":
            report = _vb.remake_plan(
                args.shots, target_seconds=args.seconds,
                clips_per_day=args.clips_per_day,
                rights_declared=args.rights)
            lines = ["%d لقطة في %dث — Veo Lite: %d يوم، %d كريدت"
                     % (report["shots"], report["target_seconds"],
                        report["veo_lite"]["days_needed"],
                        report["veo_lite"]["total_credits"]),
                     report["local_fallback"],
                     report["rights_gate"]["rule"]]
            if not report["executable"]:
                lines.append("محجوب: %s" % report["blocked_reason"])
            out.result(report, human_lines=lines)
            return 0 if report["executable"] else 1
    except _vb.BreakdownError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    except (OSError, ValueError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_parity_ledger(args, out):
    """parity-ledger — دفتر تغطية محسوب وقياس بالوسيط، قراءة فقط."""
    from lib import parity_ledger as _pl
    try:
        if args.parity_ledger_cmd == "card":
            report = _pl.card()
            out.result(report, human_lines=[
                "%s — %s" % (report["project"], report["what"]),
                "الترخيص: %s" % report["license"], report["verdict"]])
            return 0
        if args.parity_ledger_cmd == "check":
            report = _pl.check_file(args.file)
            lines = ["التغطية %s%% (%d/%d) — مستبعد عمدًا %d، مفتوح %d"
                     % (report["coverage_pct"], report["done"],
                        report["denominator"], report["counts"]["left_out"],
                        report["counts"]["open"]), report["note"]]
            if report["demoted_no_check"]:
                lines.append("نُزّل لعدم فحص مسمّى: %s"
                             % "، ".join(report["demoted_no_check"]))
            out.result(report, human_lines=lines)
            return 0
        if args.parity_ledger_cmd == "bench":
            report = _pl.bench([x for x in args.samples.split(",") if x.strip()],
                               unit=args.unit, method=args.method or "")
            out.result(report, human_lines=[
                "الوسيط %s %s من %d عينات %s — الطريقة: %s"
                % (report["median"], report["unit"], report["n"],
                   report["samples"], report["method"])])
            return 0
    except (OSError, ValueError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1


def cmd_fleet(args, out):
    """fleet — أنماط أسطول وكلاء متوازيين: فحص/تخطيط محلي قراءة فقط."""
    from lib import fleet_orca as _fo
    try:
        action = args.fleet_cmd
        if action == "plan":
            data = _fo.load_json_file(args.file)
            tasks = data.get("tasks") if isinstance(data, dict) else data
            report = _fo.plan_workspaces(tasks)
            lines = [report["note"],
                     "طبقات: %s" % " ← ".join(
                         ", ".join(layer) for layer in report["layers"])]
            lines.extend("تعارض %s بين %s"
                         % (c["file"], " و".join(c["owners"]))
                         for c in report["conflicts"])
            out.result(report, human_lines=lines)
            return 0 if report["parallel_safe"] else 1
        if action == "review":
            if not args.diff or not os.path.isfile(args.diff):
                raise ValueError("ملف diff غير موجود: %s" % args.diff)
            with open(args.diff, encoding="utf-8") as fh:
                diff_text = fh.read()
            data = _fo.load_json_file(args.file)
            notes = data.get("notes") if isinstance(data, dict) else data
            report = _fo.check_review_notes(diff_text, notes)
            out.result(report, human_lines=[report["note"]]
                       + ([report["feedback"]] if report["feedback"]
                          else []))
            return 0 if not report["orphaned"] else 1
        if action == "usage":
            data = _fo.load_json_file(args.file)
            accounts = data.get("accounts") \
                if isinstance(data, dict) else data
            report = _fo.usage_report(accounts)
            lines = [report["note"]]
            lines.extend("%s: %.1f%% مستخدم" % (r["name"], r["used_pct"])
                         for r in report["accounts"])
            out.result(report, human_lines=lines)
            return 0
        if action == "trigger":
            report = _fo.check_trigger(_fo.load_json_file(args.file))
            out.result(report, human_lines=[report["note"]])
            return 0
        if action == "jump":
            data = _fo.load_json_file(args.file)
            items = data.get("items") if isinstance(data, dict) else data
            report = _fo.jump_search(items, args.query)
            out.result(report, human_lines=[
                "%s (%d)" % (m["name"], m["score"])
                for m in report["matches"]] or ["لا تطابق"])
            return 0
        if action == "move":
            data = _fo.load_json_file(args.file)
            messages = data.get("messages") \
                if isinstance(data, dict) else data
            report = _fo.move_context(messages, args.to)
            out.result(report, human_lines=[report["text"]])
            return 0
    except (ValueError, OSError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_case_router(args, out):
    """case-router — توجيه حالات تحليل ساكن: فحص محلي قراءة فقط."""
    from lib import case_router as _cr
    try:
        action = args.case_router_cmd
        if action == "route":
            report = _cr.route_task(args.hint)
            lines = [report["note"]]
            if report["ok"]:
                lines.append("خطوات: %s" % " ← ".join(report["steps"]))
                lines.append("أدوات: %s" % ", ".join(report["tools"]))
            out.result(report, human_lines=lines)
            return 0 if report["ok"] else 1
        if action == "scope-check":
            report = _cr.scope_check(_cr.load_json_file(args.file))
            out.result(report, human_lines=[report["note"]])
            return 0 if report["ready"] else 1
        if action == "evidence-check":
            report = _cr.evidence_check(_cr.load_json_file(args.file))
            out.result(report, human_lines=[report["note"]])
            return 0 if report["ok"] else 1
        if action == "tool-index":
            names = [n.strip() for n in (args.tools or "").split(",")
                     if n.strip()] or None
            report = _cr.tool_index(names)
            out.result(report, human_lines=[
                report["note"],
                "موجود: %s" % (", ".join(report["present"]) or "لا شيء"),
                "غائب: %s" % (", ".join(report["missing"]) or "لا شيء")])
            return 0
        if action == "regression":
            data = _cr.load_json_file(args.file)
            cases = data.get("cases") if isinstance(data, dict) else data
            report = _cr.routing_regression(cases)
            out.result(report, human_lines=[report["note"]])
            return 0 if report["ok"] else 1
        if action == "journal":
            data = _cr.load_json_file(args.file)
            entries = data.get("entries") if isinstance(data, dict) \
                else data
            report = _cr.journal_lessons(entries)
            out.result(report, human_lines=[report["note"]]
                       + report["lessons"])
            return 0
    except (ValueError, OSError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_prompt_bank(args, out):
    """prompt-bank — بنك برومبتات أصلي مصنّف بلا شبكة؛
    المفضلة وآخر استخدام حالة محلية خارج المستودع."""
    from lib import prompt_bank as _pb
    try:
        action = args.prompt_bank_cmd
        if action == "list":
            if getattr(args, "fav", False):
                hits = [t for t in _pb.favorites()
                        if not args.category
                        or t["category"] == args.category]
            else:
                hits = _pb.search("", args.category or "")
            fav_ids = {t["id"] for t in _pb.favorites()}
            lines = ["%s%s [%s] %s" % (
                "★ " if t["id"] in fav_ids else "",
                t["id"], t["category"], t["title"])
                for t in hits]
            out.result({"count": len(hits), "templates": hits},
                       human_lines=lines or ["لا قوالب"])
            return 0
        if action == "fav":
            now = _pb.toggle_favorite(
                args.template_id,
                remove=getattr(args, "remove", False))
            out.result({"id": args.template_id, "favorite": now},
                       human_lines=["%s %s" % (
                           "★ أُضيف للمفضلة:" if now
                           else "أُزيل من المفضلة:",
                           args.template_id)])
            return 0
        if action == "recent":
            rows = _pb.recent(args.limit)
            lines = ["%s [%s] %s — آخر استخدام %s (%d مرة)" % (
                r["id"], r["category"], r["title"],
                r["last_used"], r["uses"]) for r in rows]
            out.result({"count": len(rows), "recent": rows},
                       human_lines=lines or
                       ["لا استخدام مسجل بعد — جرّب render"])
            return 0
        if action == "search":
            query = (getattr(args, "query", None)
                     or getattr(args, "query_pos", None) or "")
            if not query.strip():
                out.result({"count": 0, "templates": []},
                           human_lines=[
                               "اكتب كلمة البحث: prompt-bank "
                               "search هوك (أو --query هوك)"])
                return 2
            hits = _pb.search(query, args.category or "")
            lines = ["%s [%s] %s" % (t["id"], t["category"],
                                      t["title"]) for t in hits]
            out.result({"count": len(hits), "templates": hits},
                       human_lines=lines or ["لا نتائج"])
            return 0 if hits else 1
        if action == "render":
            variables = {}
            for pair in args.var or []:
                if "=" not in pair:
                    raise ValueError("متغير بلا = : %s" % pair)
                k, v = pair.split("=", 1)
                variables[k.strip()] = v.strip()
            comp = _pb.completeness(args.template_id, variables)
            text = _pb.render(
                args.template_id, variables,
                use_examples=getattr(args, "example", False))
            lines = []
            if getattr(args, "example", False) and comp["missing"]:
                lines.append(
                    "اكتمال %d/%d (%d%%) — مُلئت بالأمثلة: %s" % (
                        comp["filled"], comp["total"],
                        comp["percent"],
                        "، ".join(comp["missing"])))
            lines.append(text)
            state_error = ""
            try:
                _pb.record_use(args.template_id)
            except (ValueError, OSError) as e:
                state_error = _friendly_error(e)
                lines.append("تنبيه: لم يُسجل آخر استخدام: %s"
                             % state_error)
            out.result({"id": args.template_id, "prompt": text,
                        "completeness": comp,
                        "state_error": state_error},
                       human_lines=lines)
            return 0
        if action == "check":
            report = _pb.check_bank(_pb.load_bank_file(args.file))
            lines = ["بنك: %d عنصرًا — %s" % (
                report["count"],
                "سليم" if report["ok"] else "مشاكل:")]
            lines += report["problems"]
            out.result(report, human_lines=lines)
            return 0 if report["ok"] else 1
        if action == "export":
            text = _pb.export_markdown(args.category or "")
            out.result({"chars": len(text), "markdown": text},
                       human_lines=text.splitlines())
            return 0
        if action == "stats":
            cats = _pb.categories()
            lines = ["%s: %d" % (k, v) for k, v in cats.items()]
            out.result({"total": sum(cats.values()),
                        "categories": cats}, human_lines=lines)
            return 0
    except (ValueError, OSError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_recycle(args, out):
    """recycle — إعادة تدوير أفضل فيديوهاتنا مسودات مراجعة
    (drafts: اقتباس+مدونة+لغز بأرقام حقيقية، لا نشر
    تلقائي) وفحص تشابه قبل النشر ضد منشوراتنا فقط
    (similarity)."""
    from lib import recycle as _rc
    from lib import similarity_guard as _sim
    try:
        action = args.recycle_cmd
        if action == "drafts":
            if args.youtube:
                videos = _rc.fetch_youtube_top(
                    channel=args.channel, latest=args.latest)
            elif args.file:
                videos = _rc.load_metrics_file(args.file)
            else:
                raise ValueError(
                    "drafts يحتاج --file أرقام أو --youtube")
            result = _rc.build_drafts(
                videos, top=args.top, out_dir=args.out)
            lines = ["مسودات إعادة تدوير للمراجعة فقط "
                     "(لا نشر تلقائي): %d" % result["count"]]
            for d in result["drafts"]:
                lines.append(
                    "#%d %s — %s مشاهدة، تشابه مع المصدر "
                    "%.0f%%%s%s" % (
                        d["rank"], d["title"],
                        format(d["views"], ","),
                        d["similarity_to_source"] * 100,
                        "، يحتاج عبرة" if d["needs_moral"]
                        else "",
                        " ← " + d["path"] if d.get("path")
                        else ""))
            if not args.out:
                for d in result["drafts"]:
                    lines += ["", d["draft"]]
            out.result(result, human_lines=lines)
            return 0
        if action == "similarity":
            text = args.text or ""
            if args.text_file:
                with open(os.path.expanduser(args.text_file),
                          encoding="utf-8") as f:
                    text = f.read()
            report = _sim.check_against_file(
                text, corpus_path=args.corpus,
                exclude_title=args.exclude_title)
            out.result(report,
                       human_lines=[report["detail"],
                                    report["scope"]])
            return 0 if report["ok"] is not False else 1
    except (ValueError, OSError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_growth_kit(args, out):
    """growth-kit — مقترحات قصص من تعليقات الجمهور، مصغرات
    A/B مربوطة بالأداء، وتتبع سلاسل عبر المنصات."""
    from lib import growth_kit as _gk
    try:
        action = args.growth_cmd
        if action == "proposals":
            comments = _gk.load_comments(args.file)
            titles = []
            if args.queue:
                with open(os.path.expanduser(args.queue),
                          encoding="utf-8") as f:
                    titles = [ln.strip("# -*0123456789.").strip()
                              for ln in f if ln.strip()]
            result = _gk.build_proposals(
                comments, top=args.top, existing_titles=titles)
            lines = ["مقترحات قصص للمراجعة (لا نشر تلقائي) "
                     "من %d تعليقًا:" % result["comments_seen"]]
            for pr in result["proposals"]:
                lines.append("#%d [%s ×%d، %d إعجاب] %s%s" % (
                    pr["rank"], pr["kind"], pr["count"],
                    pr["likes"], pr["proposal"],
                    " — احتمال تكرار مع الطابور"
                    if pr["possible_duplicate"] else ""))
            out.result(result, human_lines=lines)
            return 0
        if action == "thumb-ab":
            hooks = ([h.strip() for h in args.hooks.split("|")]
                     if args.hooks else None)
            result = _gk.make_thumb_variants(
                args.video, args.title, args.out,
                count=args.count, hooks=hooks)
            lines = ["متغيرات مصغرة A/B:"]
            for v in result["variants"]:
                lines.append("%s) %s ← %s" % (
                    v["variant"], v["hook"], v["path"]))
            out.result(result, human_lines=lines)
            return 0
        if action == "thumb-record":
            result = _gk.record_thumb_choice(
                args.variant, views=args.views,
                source=args.source,
                perf_file=args.perf_file,
                platform=args.platform,
                published_at=args.published_at,
                duration_s=args.duration_s)
            out.result(result, human_lines=[
                "سُجّل اختيار المتغير %s" % args.variant])
            return 0
        if action == "series-add":
            result = _gk.series_add(
                args.series, args.part, args.platform,
                url=args.url, path=args.file)
            out.result(result, human_lines=[
                "سُجّل: %s جزء %d على %s" % (
                    args.series, args.part, args.platform)])
            return 0
        if action == "series-show":
            result = _gk.series_show(series=args.series,
                                     path=args.file)
            lines = []
            for srec in result["series"]:
                lines.append("سلسلة «%s»:" % srec["series"])
                for part in srec["parts"]:
                    lines.append(
                        "  جزء %d: نُشر على %s؛ ينقص %s" % (
                            part["part"],
                            "، ".join(part["published_on"]) or "لا شيء",
                            "، ".join(part["missing_on"]) or "لا شيء"))
            out.result(result, human_lines=lines or
                       ["لا سلاسل مسجلة بعد"])
            return 0
        if action == "slot-plan":
            hours = [h.strip() for h in args.hours.split(",")
                     if h.strip()]
            result = {"plan": _gk.slot_experiment_plan(
                hours, days=args.days, per_day=args.per_day)}
            lines = ["خطة تجربة مواعيد (اقتراح، لا تغيير كرونات):"]
            for d in result["plan"]["schedule"]:
                lines.append("  يوم %d: %s" % (
                    d["day"], "، ".join(
                        "%02d:00" % h for h in d["hours"])))
            lines.append(result["plan"]["record"])
            if args.followers is not None:
                result["duration_ladder"] = _gk.duration_ladder(
                    args.followers)
                lines.append("سلّم مدة (%s): شورت %s؛ طويل %s" % (
                    result["duration_ladder"]["stage"],
                    result["duration_ladder"]["short"],
                    result["duration_ladder"]["long"]))
            if args.trials:
                trials = _gk._load_json(args.trials, "ملف التجارب")
                if isinstance(trials, dict):
                    trials = trials.get("trials") or []
                result["evaluation"] = _gk.evaluate_slot_trials(
                    trials)
                lines.append(result["evaluation"]["verdict"])
            out.result(result, human_lines=lines)
            return 0
        if action == "pronounce-check":
            text = args.text or ""
            if args.text_file:
                with open(os.path.expanduser(args.text_file),
                          encoding="utf-8") as f:
                    text = f.read()
            result = _gk.pronounce_check(text, path=args.file)
            lines = ["نص التسجيل: %s" % result["text_for_tts"]]
            lines += ["طُبّق: %s ← %s" % (a["word"], a["say"])
                      for a in result["applied"]]
            lines += ["مشكوك: %s (%s)" % (x["word"], x["reason"])
                      for x in result["suspects"]]
            out.result(result, human_lines=lines)
            return 0
        if action == "pronounce-add":
            result = _gk.pronounce_add(args.word, args.say,
                                       path=args.file)
            out.result(result, human_lines=[
                "أُضيف للقاموس: %s ← %s" % (args.word, args.say)])
            return 0
        if action in ("retention-link", "viral-alert", "funnel",
                      "question-bank"):
            data = _gk._load_json(args.file, "ملف الأرقام")
            if isinstance(data, dict):
                data = (data.get("records") or data.get("videos")
                        or data.get("posts")
                        or data.get("comments") or [])
            fn = {"retention-link": _gk.retention_sentence_link,
                  "viral-alert": _gk.viral_alert,
                  "funnel": _gk.funnel_report,
                  "question-bank": _gk.question_bank}[action]
            result = fn(data)
            out.result(result, human_lines=[
                result.get("note", "تم القياس")])
            return 0
    except (ValueError, OSError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_dilemma_votes(args, out):
    """dilemma-votes — عدّ أصوات «اكتب 1 أو 2» (أو كلمة
    مفتاحية) من ملف تعليقات يملكه المشغّل، قراءة فقط."""
    from lib import dilemma_votes as _dv
    try:
        options = tuple(o.strip() for o in
                        (args.options or "1,2").split(",")
                        if o.strip())
        comments = _dv.load_comments(args.file)
        result = _dv.tally(comments, options=options,
                           dedupe_authors=not args.no_dedupe)
    except _dv.DilemmaVotesError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    out.result(result,
               human_lines=_dv.format_report(result).splitlines())
    return 0


def cmd_scene_style(args, out):
    """scene-style — كتالوج أساليب مشاهد أصلية لقصص عربية:
    list وsuggest (حتى 3 + ترشيح مبرر) وrecipe قابلة للنسخ
    وshot-test قبل الإنتاج الكامل؛ قراءة فقط بلا شبكة."""
    from lib import scene_style as _ss
    try:
        action = args.scene_style_cmd
        if action == "list":
            styles = _ss.list_styles(args.tag or "")
            out.result({"count": len(styles), "styles": styles},
                       human_lines=_ss.format_list(styles)
                       if styles else ["لا أسلوب بهذا الوسم"])
            return 0 if styles else 1
        if action == "suggest":
            result = _ss.suggest(mood=args.mood or "",
                                 genre=args.genre or "",
                                 text=args.text or "")
            out.result(result,
                       human_lines=_ss.format_suggest(result))
            return 0
        if action == "recipe":
            result = _ss.recipe(args.style_id,
                                scene=args.scene or "",
                                kind=args.kind)
            out.result(result,
                       human_lines=result["copy_block"]
                       .splitlines())
            return 0
        if action == "shot-test":
            result = _ss.shot_test(style_id=args.style or "",
                                   scene=args.scene or "",
                                   seconds=args.seconds)
            out.result(result,
                       human_lines=_ss.format_shot_test(result))
            return 0
    except _ss.SceneStyleError as e:
        out.result({"ok": False, "error": str(e)},
                   human_lines=["فشل: %s" % e])
        return 1
    return 2


def _make_progress(label, total=None, json_mode=False):
    """مؤشر تقدم stderr فقط (lib.progress) — صامت في --json
    والأنابيب والبيئة المعطّلة، فلا يلوّث stdout أبدًا."""
    from lib import progress as _progress
    return _progress.make_progress(total=total, label=label,
                                   json_mode=json_mode)


def cmd_doctor(cfg, fix=False, accounts_flag=False, llm_flag=False,
               lang="ar", as_json=False):
    """فحص بيئة studio (تقرير PASS/FAIL صادق).

    --fix يصلح ما يمكن (config.yaml من المثال + إنشاء مجلدي
    الفيديو والتشغيل) ثم يعيد الفحص.
    --accounts يضيف قسمًا منفصلًا بعدّاده الخاص لفحوصات الحسابات
    (فيسبوك/يوتيوب/Veo/TikTok/Instagram — قراءة فقط).
    --llm يضيف قسمًا منفصلًا لفحوصات سلسلة LLM (بوابة
    OmniRoute + مساعد Gemini — قراءة فقط).
    --json (ع20) يرجع وثيقة واحدة
    {"ok", "problems", "warnings", "checks": [{id, status, message,
    fix}]} (الأساسية + فحص الترخيص + فحوص المضيف) وخروج 7 عند
    أي FAIL؛ ومع --fix تُضاف fixed/unfixed. أقسام --accounts
    و--llm لا تدخل وثيقة JSON.

    (الجولة v0.1.41: سطرا الغلاف هنا مترجمان؛ وجسم تقرير
    lib/doctor.py يبقى عربيًا — خارج الحزمة.)
    """
    here = os.path.dirname(os.path.abspath(__file__))
    _bar = _make_progress("فحص البيئة", total=3, json_mode=as_json)
    _bar.step("الفحوصات الأساسية")
    if as_json:
        from lib import cli_output as _cli_output
        out = _cli_output.Output(json_mode=True)
        checks = doctor.run_checks(cfg)
        fixed_names = []
        unfixed_names = []
        if fix:
            fixed = doctor.apply_fixes(checks, cfg, studio_dir=here)
            checks = fixed["checks"]
            fixed_names = fixed["fixed"]
            unfixed_names = fixed["unfixed"]
        checks = checks + [license_lib.doctor_check()]
        checks = checks + doctor.run_host_checks(cfg)
        report = doctor.to_json_report(checks)
        if fix:
            report["fixed"] = fixed_names
            report["unfixed"] = unfixed_names
        _bar.done()
        out.result(report)
        return 0 if report["ok"] else doctor.DOCTOR_FAIL_EXIT
    if fix:
        initial = doctor.run_checks(cfg)
        fixed = doctor.apply_fixes(initial, cfg, studio_dir=here)
        if fixed["fixed"]:
            print("أُصلح: %s" % "، ".join(fixed["fixed"]))
        if fixed["unfixed"]:
            print("تعذّر إصلاح: %s" % "، ".join(fixed["unfixed"]))
        checks = fixed["checks"]
    else:
        checks = doctor.run_checks(cfg)
    # فحص الترخيص (جولة v0.1.43): حالة التجربة/الرخصة — يرفع
    # عدّاد doctor الكلي إلى 36 (35 في run_checks + هذا الفحص).
    _bar.step("فحص الترخيص")
    checks = checks + [license_lib.doctor_check()]
    text, errors, warnings = doctor.format_report(checks)
    _bar.done()
    print(text)
    if accounts_flag:
        _bar = _make_progress("فحص الحسابات", total=1)
        _bar.step("الحسابات")
        from lib import accounts as accounts_lib
        acc = accounts_lib.run_account_checks(cfg)
        acc_text, acc_errors, acc_warnings = doctor.format_report(acc)
        print(i18n_lib.t("doctor_accounts_section", lang, len(acc)))
        _bar.done()
        print(acc_text)
        errors += acc_errors
        warnings += acc_warnings
    if llm_flag:
        _bar = _make_progress("فحص سلسلة LLM", total=1)
        _bar.step("سلسلة LLM")
        llm_checks = doctor.run_llm_checks(cfg)
        llm_text, llm_errors, llm_warnings = doctor.format_report(
            llm_checks)
        print(i18n_lib.t("doctor_llm_section", lang, len(llm_checks)))
        _bar.done()
        print(llm_text)
        errors += llm_errors
        warnings += llm_warnings
    return 0 if errors == 0 else 1


# ------------------------------------------------- أدوات داخلية صغيرة
# أوامر CLI مسماة بأفعال (google-flow-mcp §6.10 بند 10 +
# §8.3.1 بند 3.1): أغلفة رقيقة فوق سجل الأدوات الداخلية في
# lib/concat_mcp.py — بلا منطق جديد هنا؛ المنطق والربط بدوال
# العمال في concat_mcp. كل أمر يرجع 0 عند النجاح، و1 عند فشل
# الاستدعاء (ومنها غياب دالة عامل — «واجهة مطلوبة»)، و2 عند
# مدخل باطل.
def _json_safe(value):
    """حوّل نتيجة أداة إلى قيمة صالحة لـJSON (dict/list/
    أوليات؛ والكائنات ← قاموس سماتها العامة؛ والباقي ← نص)."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if hasattr(value, "__dict__"):
        return _json_safe(vars(value))
    return str(value)


def _tool_result_text(result):
    """نص بشري قصير لنتيجة أداة (dict ← الحالة أولًا ثم
    المعرّف، وإلا str)."""
    if isinstance(result, dict):
        for key in ("status", "state", "job_id", "id"):
            if result.get(key) is not None:
                return "%s=%s" % (key, result[key])
        return json.dumps(result, ensure_ascii=False, allow_nan=False)
    if result is None:
        return "لا نتيجة"
    return str(result)


def _run_internal_tool(name, human, out=None, **kwargs):
    """استدعِ أداة داخلية واصدر نتيجتها (JSON آمن + سطر بشري)."""
    from lib import concat_mcp
    try:
        result = concat_mcp.call_tool(name, **kwargs)
    except concat_mcp.ConcatError as e:
        return _emit_err(out, str(e), code=1)
    doc = {"ok": True, "tool": name, "result": _json_safe(result)}
    return _emit_ok(out, doc, human=human(result))


def cmd_generate_clip(prompt, aspect="9:16", duration_seconds=8,
                      out=None):
    """generate-clip: ابدأ توليد مقطع من برومبت (يرجع job_id فورًا)."""
    return _run_internal_tool(
        "generate-clip",
        lambda r: "بدأ توليد المقطع: %s" % _tool_result_text(r),
        out, prompt=prompt, aspect=aspect,
        duration_seconds=duration_seconds)


def cmd_check_job(job_id, wait_seconds=45, out=None):
    """check-job: افحص مهمة بالمعرّف مع انتظار حتى 45 ثانية."""
    return _run_internal_tool(
        "check-job",
        lambda r: "حالة المهمة %s: %s"
                  % (job_id, _tool_result_text(r)),
        out, job_id=job_id, wait_seconds=wait_seconds)


def cmd_show_latest(kind=None, out=None, cfg=None):
    """show-latest: اعرض أحدث مخرج بمسار ملفه file_path.

    المصدر الأول سجل التوليد (job_registry عبر الأداة
    الداخلية)؛ وإن لم يحمل نتيجة بمسار، رجوع أخير لمسح
    القرص (lib.state_unify.latest_output_file) داخل runs
    وvideos — فلا يخرج «لا مخرجات» وملف حقيقي موجود."""
    from lib import concat_mcp
    result = None
    try:
        result = concat_mcp.call_tool("show-latest", kind=kind)
    except concat_mcp.ConcatError:
        result = None
    if not (isinstance(result, dict) and result.get("file_path")) \
            and cfg is not None and kind in (None, "video", "image"):
        from lib import state_unify
        runs_dir = expand((cfg.get("paths") or {}).get("runs_dir")
                          or os.path.join(STUDIO_DIR, "runs"))
        found = state_unify.latest_output_file(runs_dir, kind=kind)
        if found:
            result = found
    if isinstance(result, dict) and result.get("file_path"):
        doc = {"ok": True, "tool": "show-latest",
               "file_path": result["file_path"],
               "result": _json_safe(result)}
        return _emit_ok(out, doc,
                        human="أحدث مخرج: %s" % result["file_path"])
    if result:
        doc = {"ok": True, "tool": "show-latest",
               "result": _json_safe(result)}
        return _emit_ok(out, doc,
                        human="أحدث مخرج: %s"
                        % _tool_result_text(result))
    return _emit_ok(out, {"ok": True, "tool": "show-latest",
                          "file_path": None, "result": None},
                    human="لا مخرجات بعد")


def cmd_build_storyboard(brief, target_seconds=50, out=None):
    """build-storyboard: حوّل موجز قصة إلى ستوريبورد لقطات."""
    from lib import concat_mcp
    try:
        shots = concat_mcp.call_tool(
            "build-storyboard", brief=brief,
            target_seconds=target_seconds)
    except concat_mcp.ConcatError as e:
        return _emit_err(out, str(e), code=1)
    lines = ["الستوريبورد: %d لقطة (المدة المستهدفة %d ثانية)"
             % (len(shots), target_seconds)]
    for i, shot in enumerate(shots, 1):
        lines.append("%d) إطار: %s | حركة: %s | راوٍ: %s (%.0f ث)"
                     % (i, shot["frame_prompt"], shot["motion_prompt"],
                        shot["narrator_text"],
                        float(shot["duration_seconds"])))
    doc = {"ok": True, "tool": "build-storyboard",
           "result": _json_safe(shots)}
    return _emit_ok(out, doc, human="\n".join(lines))


def cmd_rank_ideas(ideas_file=None, ideas=None, out=None):
    """rank-ideas: رتّب أفكار قصص من ملف JSON (قائمة أفكار)."""
    if ideas is None:
        if not ideas_file:
            return _emit_err(
                out, "rank-ideas يحتاج --ideas-file "
                     "(ملف JSON بقائمة أفكار)",
                hint="مثال: rank-ideas --ideas-file ideas.json",
                code=2)
        try:
            with open(expand(ideas_file), encoding="utf-8") as f:
                ideas = json.load(f)
        except OSError as e:
            return _emit_err(out, "تعذّرت قراءة ملف الأفكار: %s" % e,
                             code=1)
        except ValueError as e:
            return _emit_err(out, "ملف الأفكار ليس JSON صالحًا: %s" % e,
                             code=2)
    from lib import concat_mcp
    try:
        ranked = concat_mcp.call_tool("rank-ideas", ideas=ideas)
    except concat_mcp.ConcatError as e:
        return _emit_err(out, str(e), code=1)
    lines = ["الأفكار مرتبة (الأفضل أولًا):"]
    for i, idea in enumerate(_json_safe(ranked), 1):
        text = (idea if isinstance(idea, str)
                else json.dumps(idea, ensure_ascii=False, allow_nan=False))
        lines.append("%d) %s" % (i, text))
    doc = {"ok": True, "tool": "rank-ideas",
           "result": _json_safe(ranked)}
    return _emit_ok(out, doc, human="\n".join(lines))


def cmd_review_draft(draft_id, decision, note="", out=None):
    """review-draft: راجع مسودة بقرار صريح (approve | fix | reject)."""
    return _run_internal_tool(
        "review-draft",
        lambda r: "رُوجعت المسودة %s: القرار %s"
                  % (draft_id, decision),
        out, draft_id=draft_id, decision=decision, note=note)


def cmd_protect(cfg):
    """فحص حماية المشروع — تقرير عربي واحد: سلامة الملفات +
    صلاحياتها + مسح الأسرار + آخر نسخة احتياطية.
    قراءة فقط — لا يحذف ولا يحجر ولا يعدّل أي ملف.
    الخروج 1 عند أي خطأ أساسي، و0 مع التحذيرات أو الفحوصات
    غير المتاحة (تُطبع كـ [غير متاح])."""
    results = protect_lib.run_all()
    text, errors, _warnings = protect_lib.format_report(results)
    print(text)
    return 0 if errors == 0 else 1


# ------------------------------------------------------------------- demo
def cmd_demo(cfg, out_path=None, backend="headless", dry_run=False):
    """نفّذ القصة التجريبية المدمجة (مسار مجاني فقط)."""
    if out_path is None:
        out_path = os.path.join(
            expand(cfg["paths"]["videos_dir"]),
            "demo-%s.mp4" % time.strftime("%Y%m%d-%H%M%S"))
    if dry_run:
        # د1: --dry-run مع --demo يطبع الخطة بلا أي ريندر وبلا أي
        # كتابة ملفات — لا سجل تشغيل ولا بيان مصدر ولا فيديو.
        _plan = demo.run_demo(cfg, expand(out_path), backend=backend,
                              dry_run=True)
        print("وضع تجريبي — الديمو (بلا ريندر وبلا كتابة ملفات):")
        print("القصة: %s" % _plan["title"])
        print("الهوك: %s" % _plan["hook"])
        print("المشاهد: %d — الخلفية: %s — الأبعاد: %dx%d"
              % (_plan["scenes"], _plan.get("backend", backend),
                 _plan["width"], _plan["height"]))
        print("المخرج المتوقع: %s (لن يُنشأ في الوضع التجريبي)"
              % expand(out_path))
        return _plan
    # سجل تشغيل (جولة v0.1.37).
    _demo_settings = run_record.resolve_settings(
        cfg, {"backend": backend, "story": "demo"})
    run_record.print_settings(_demo_settings)
    _demo_record, _ = run_record.begin_record(
        expand(cfg["paths"]["runs_dir"]), "demo", _demo_settings)
    try:
        result = demo.run_demo(cfg, expand(out_path), backend=backend)
    except Exception as e:
        run_record.finish_record(_demo_record, "failed", error=e)
        raise
    run_record.finish_record(_demo_record, "done",
                             outputs=[result["output"]])
    # بيان مصدر (جولة v0.1.37).
    try:
        _demo_scenes = [
            {"scene": i + 1, "text": s}
            for i, s in enumerate(demo.load_demo()["scenes"])]
        _man = manifest_lib.build_manifest(
            result["output"], title=result["title"], hook=result["hook"],
            story="\n\n".join(demo.load_demo()["scenes"]),
            moral=result["moral"], source="demo",
            scenes=_demo_scenes,
            narration={"voice": (cfg.get("narration") or {}).get(
                "voice", "piper")},
            extra={"backend": result.get("backend", backend)})
        _mp = manifest_lib.write_manifest(result["output"], _man)
        print("بيان المصدر: %s" % _mp)
    except Exception as e:
        print("تحذير: تعذرت كتابة بيان المصدر (%s) — الفيديو سليم" % e)
    print("فيديو التجربة: %s (%.1f ثانية، %d مشاهد، %.1f ميجا، "
          "%.0f ثانية ريندر)"
          % (result["output"], result["duration"],
             len(demo.load_demo()["scenes"]),
             result["size_bytes"] / (1024 * 1024), result["seconds"]))
    print("العنوان: %s" % result["title"])
    print("الهوك: %s" % result["hook"])
    print("العبرة: %s" % result["moral"])
    return result


# ---------------------------------------------------------------- publish
YT_DEFAULT_TAGS = ["قصص وعبر", "قصص واقعية", "قصص مؤثرة", "حكايات"]


def cmd_publish(cfg, video, title, caption, thumbnail=None,
                platforms=("facebook", "youtube"), page_id=None,
                schedule=None, privacy=None, tags=None, dry_run=False,
                skip_check=False, skip_caption_check=False,
                allow_missing_manifest=False, generate_meta=False,
                part=1, parts=1, lang="ar", ai_voice=False,
                caption_qc=True, out=None):
    """انشر فيديوًا واحدًا على فيسبوك و/أو يوتيوب.

    يرجع 0 فقط إن نُشر على كل المنصات المطلوبة فعلًا؛ وإن نُشر بعضها
    فقط (أو كُتبت حزمة يوتيوب اليدوية بدل الرفع) يرجع 1 مع شرح
    ما بقي. --dry-run يطبع الحمولة الدقيقة دون نشر أي شيء.
    فحص امتثال الكابشن مسبق افتراضيًا (يرفض أي بوابة متابعة/
    تعليق)؛ و--skip-caption-check للتجاوز الصريح فقط.

    (الجولة v0.1.41: سطور البوابات ونتائج المنصات هنا مترجمة؛
    ونصوص المكتبات — بيان المصدر وcaption_check وcheck
    وsocial_lib — تبقى عربية.)
    """
    video = expand(video)
    if not os.path.isfile(video):
        return _emit_err(
            out, i18n_lib.t("publish_video_missing", lang, video),
            hint="تأكد من مسار الفيديو (أو أنتجه أولًا بأمر run)",
            code=1)
    # بوابة بيان المصدر (جولة v0.1.37): فيديو جديد بلا بيان لا يُنشر
    # إلا بتجاوز صريح؛ legacy تحذير فقط؛ عدم تطابق البصمة تحذير
    # (الفيديو تغيّر بعد البيان — غالبًا إضافة شعار).
    manifest_status, manifest_issues = manifest_lib.verify_manifest(video)
    if manifest_status == "missing" and not dry_run \
            and not allow_missing_manifest:
        return _emit_err(
            out, i18n_lib.t("publish_manifest_reject", lang,
                            manifest_issues[0]),
            hint="%s\n%s" % (
                i18n_lib.t("publish_manifest_hint", lang, video),
                i18n_lib.t("publish_manifest_allow", lang)),
            code=1)
    if manifest_status in ("legacy", "mismatch", "invalid"):
        print(i18n_lib.t("publish_manifest_warn", lang,
                         "; ".join(manifest_issues)))
    elif manifest_status == "missing":
        print(i18n_lib.t("publish_manifest_warn", lang,
                         manifest_issues[0])
              + (" (في النشر الحقيقي يُرفض الفيديو الجديد بلا بيان)"
                 if lang == "ar"
                 else " (in a real publish, a new video without a "
                      "manifest is refused)"))
    if schedule and int(schedule) <= int(time.time()):
        return _emit_err(
            out, i18n_lib.t("publish_schedule_past", lang),
            hint="اختر موعدًا في المستقبل (صيغة ISO أو +دقائق)",
            code=1)
    # سطر الإفصاح (جولة v0.1.43): صوت Supertonic في بيان الفيديو
    # يفرض «صوت مولّد بالذكاء الاصطناعي» في الكابشن والوصف —
    # يُكتشف من البيان تلقائيًا، أو بعلَم --ai-voice الصريح.
    if not ai_voice:
        _man = manifest_lib.load_manifest(video)
        if _man and ((_man.get("narration") or {}).get("voice")
                     == "supertonic-M1"):
            ai_voice = True
    page_id = page_id or cfg.get("publish", {}).get("page_id") or ""
    privacy = privacy or cfg.get("publish", {}).get("youtube_privacy") \
        or "public"
    # توليد بيانات النشر (جولة v0.1.39 — --generate-meta): العنوان
    # والوصف والوسوم من نص القصة عبر سلسلة LLM مع بديل محلي
    # بلا شبكة عند الفشل؛ والقيم الصريحة (--caption/--tags)
    # تغلب المولّدة. يُبنى قبل الكابشن والوصف أدناه.
    if generate_meta:
        def _meta_chat(prompt):
            text, _via, _model = _llm_chat(
                cfg, prompt, max_tokens=300, temperature=0.7)
            return text
        _meta = publish_meta_lib.generate_publish_meta(
            {"title": title, "text": caption or title},
            part=part, parts=parts, chat_fn=_meta_chat)
        _pub = publish_meta_lib.format_for_publish(_meta)
        title = _pub["title"] or title
        if not caption:
            caption = _pub["caption"]
        if tags is None and _pub["tags"]:
            tags = [t.strip() for t in _pub["tags"].split(",")
                    if t.strip()]
        print(i18n_lib.t("publish_meta_generated", lang,
                         _meta.get("source"), title))
    tags = tags if tags is not None else list(YT_DEFAULT_TAGS)
    # دمج وسوم بحدود المنصة (جولة التكييف الشامل — نمط
    # Y2A-Auto): الثابتة أولًا والمولّدة تملأ الباقي بسقف
    # يوتيوب؛ وسوم المستخدم الصريحة تُسقَّف وتُزال مكرراتها فقط.
    from lib import tag_merge as _tag_merge
    if generate_meta or tags == list(YT_DEFAULT_TAGS):
        tags = _tag_merge.merge_tags(list(YT_DEFAULT_TAGS), tags,
                                     "youtube")
    else:
        tags = _tag_merge.merge_tags(tags, [], "youtube")
    fb_caption = yt_desc = yt_title = None
    try:
        if "facebook" in platforms:
            fb_caption = publish.build_caption(title, caption,
                                               ai_voice=ai_voice)
        if "youtube" in platforms:
            yt_desc = publish.build_youtube_description(
                title, caption, ai_voice=ai_voice)
            yt_title = publish.build_youtube_title(title)
    except publish.PublishError as e:
        return _emit_err(
            out, i18n_lib.t("publish_meta_error", lang, e),
            hint="راجع العنوان والكابشن (الطول والأحرف المسموحة)",
            code=1)
    thumb = expand(thumbnail) if thumbnail else None
    if thumb and not os.path.isfile(thumb):
        return _emit_err(
            out, i18n_lib.t("publish_thumb_missing", lang, thumb),
            hint="تأكد من مسار المصغرة أو احذف --thumbnail",
            code=1)
    # فحص امتثال الكابشن مسبق افتراضيًا: أي جملة تجعل الجزء التالي
    # مشروطًا بالمتابعة أو التعليق ترفض النشر كله قبل أي فحص فيديو
    # أو طباعة حمولة. --skip-caption-check للتجاوز الصريح فقط.
    # الكابشن النهائي يُعرض دائمًا قبل النشر (تجريبي وحقيقي).
    from lib import caption_check
    if "facebook" in platforms and not skip_caption_check:
        cap_result = caption_check.check_caption(fb_caption)
        print(i18n_lib.t("publish_caption_final", lang, len(fb_caption)))
        print("   " + fb_caption.replace("\n", "\n   "))
        if not cap_result["ok"]:
            print(i18n_lib.t("publish_caption_rejected", lang))
            for issue in cap_result["issues"]:
                print("  - «%s» (%s)"
                      % (issue["sentence"], issue["reason"]))
            if cap_result["fixed"]:
                print(i18n_lib.t("publish_caption_suggested", lang))
                print("   " + cap_result["fixed"].replace("\n", "\n   "))
            else:
                print(i18n_lib.t("publish_caption_hook_blocked", lang))
            print(i18n_lib.t("publish_caption_retry", lang))
            return _emit_err(
                out, "%s: %s" % (
                    i18n_lib.t("publish_caption_rejected", lang),
                    "; ".join("«%s» (%s)" % (i["sentence"], i["reason"])
                              for i in cap_result["issues"])),
                hint=i18n_lib.t("publish_caption_retry", lang),
                code=1, human=False)
    elif "facebook" in platforms:
        print(i18n_lib.t("publish_caption_final_skipped", lang,
                         len(fb_caption)))
        print("   " + fb_caption.replace("\n", "\n   "))
    # فحص جودة مسبق افتراضي قبل أي نشر (أو معاينة): فيديو فاشل
    # لا يُنشر ولا تُطبع حمولته. --skip-check للتجاوز الصريح فقط.
    if not skip_check:
        try:
            result = check_lib.run_checks(
                video, use_cache=True, progress=True,
                json_mode=bool(out is not None and out.json_mode))
        except check_lib.CheckError as e:
            _print_translated("تعذر فحص الجودة قبل النشر", e, "check",
                              lang)
            print(i18n_lib.t("publish_check_fix_hint", lang))
            return _emit_err(
                out, "%s: %s" % (i18n_lib.translate_prefix(
                    "تعذر فحص الجودة قبل النشر", lang), e),
                hint=i18n_lib.t("publish_check_fix_hint", lang),
                code=1, human=False)
        print(check_lib.format_report(result))
        if not result["passed"]:
            return _emit_err(
                out, i18n_lib.t("publish_check_failed", lang),
                hint="شغّل `python3 studio.py check --video %s` لرؤية "
                     "الفحوصات الفاشلة" % video,
                code=1)
    # بوابة بنية الكابشن (جولة التكييف الشامل): ملف كابشن شقيق
    # فاشل البنية يحجب النشر قبل أي رفع؛ بلا ملف لا أثر،
    # والتعطيل صريح بـ --no-caption-qc.
    if caption_qc and not skip_check:
        from lib import caption_timeline_qc as _cap_qc
        _gate = _cap_qc.gate_check(video, enabled=True)
        if _gate is not None:
            print(_gate["detail"])
            if not _gate["ok"]:
                return _emit_err(
                    out, _gate["detail"],
                    hint="أصلح ملف الكابشن الشقيق أو عطّل البوابة "
                         "صراحة بـ --no-caption-qc",
                    code=1, human=False)
    if dry_run:
        print(i18n_lib.t("publish_dry_header", lang))
        if "facebook" in platforms:
            try:
                argv = publish.facebook_argv(page_id, video, fb_caption,
                                             schedule)
            except publish.PublishError as e:
                # وضع تجريبي بلا page-id (أو بلا facebook-cli):
                # المعاينة نفسها هي المطلوب، فاعرض الكابشن
                # ونبّه إلى الناقص بدل الفشل (ج1 — 2026-12-07:
                # كان أول `publish --dry-run` للمستخدم الجديد
                # يفشل هنا دائمًا لأن `page_id` فارغ افتراضيًا).
                # النشر الحقيقي (أدناه) يبقى صارمًا كما هو.
                if not page_id or "facebook-cli غير متاح" in str(e):
                    print(i18n_lib.t("publish_fb_reel", lang,
                                     page_id or "?"))
                    print(i18n_lib.t("publish_caption_chars", lang,
                                     len(fb_caption)))
                    print("   " + fb_caption.replace("\n", "\n   "))
                    print(i18n_lib.t("publish_fb_dry_gap", lang, e))
                else:
                    return _emit_err(
                        out, i18n_lib.t("publish_fb_build_fail", lang, e),
                        hint="راجع بيانات النشر (الصفحة والفيديو "
                             "والكابشن)",
                        code=1)
            else:
                import shlex
                print(i18n_lib.t("publish_fb_reel", lang, page_id or "?"))
                print("   " + " ".join(shlex.quote(a) for a in argv))
                if schedule:
                    print(i18n_lib.t("publish_scheduled_at", lang,
                                     publish.format_schedule(schedule)))
                print(i18n_lib.t("publish_caption_chars", lang,
                                 len(fb_caption)))
                print("   " + fb_caption.replace("\n", "\n   "))
        if "youtube" in platforms:
            payload = publish.youtube_payload(
                yt_title, yt_desc, tags, privacy, schedule,
                thumbnail=thumb)
            print(i18n_lib.t("publish_yt_payload", lang))
            print(json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False))
        if "tiktok" in platforms:
            try:
                res = social_lib.dry_run_summary(
                    "tiktok", video, title, caption, thumbnail=thumb)
            except social_lib.SocialPublishError as e:
                return _emit_err(
                    out, i18n_lib.t("publish_tiktok_build_fail", lang, e),
                    hint="راجع بيانات النشر (العنوان والكابشن)",
                    code=1)
            print(i18n_lib.t("publish_tiktok_header", lang))
            print("   " + res["summary"])
            print(json.dumps(res["payload"], ensure_ascii=False, indent=2, allow_nan=False))
            print(i18n_lib.t("publish_tiktok_unverified", lang))
        if "instagram" in platforms:
            ig_user_id = (cfg.get("publish") or {}).get(
                "instagram_user_id")
            try:
                res = social_lib.dry_run_summary(
                    "instagram", video, title, caption,
                    ig_user_id=ig_user_id, thumbnail=thumb)
            except social_lib.SocialPublishError as e:
                return _emit_err(
                    out, i18n_lib.t("publish_ig_build_fail", lang, e),
                    hint="راجع بيانات النشر ومعرّف حساب إنستغرام",
                    code=1)
            print(i18n_lib.t("publish_ig_header", lang))
            print("   " + res["summary"])
            print(json.dumps(res["payload"], ensure_ascii=False, indent=2, allow_nan=False))
            print(i18n_lib.t("publish_ig_unverified", lang))
        return _emit_ok(out, {"dry_run": True, "video": video,
                              "platforms": list(platforms),
                              "scheduled": bool(schedule)})
    ok = True
    # نتائج المنصات للوثيقة (المرحلة 1): تُملأ أدناه لكل منصة.
    results = {}
    if "facebook" in platforms:
        try:
            res = publish.post_facebook(page_id, video, fb_caption,
                                        schedule)
            print(i18n_lib.t("publish_fb_done", lang,
                             i18n_lib.t("publish_fb_scheduled", lang)
                             if res["state"] == "scheduled"
                             else i18n_lib.t("publish_fb_published", lang),
                             res["post_id"]))
            results["facebook"] = {"state": res["state"],
                                   "post_id": res["post_id"]}
            if schedule:
                print(i18n_lib.t("publish_scheduled_at", lang,
                                 publish.format_schedule(schedule)))
        except publish.PublishError as e:
            print(i18n_lib.t("publish_fb_failed", lang, e))
            results["facebook"] = {"state": "failed", "error": str(e)}
            ok = False
    # مسارات رفع احتياطية (جولة التكييف الشامل — نمط Y2A-Auto):
    # مسار API أولًا، وفشله (لا توكن/رفض) يسقط لحزمة يدوية
    # جاهزة بدل فشل عارٍ، مع سجل محاولات في النتيجة والتقرير.
    from lib import route_fallback as _routes

    def _route_log_ar(platform_ar, log):
        for entry in log:
            if not entry["ok"]:
                print("مسار %s «%s» فشل: %s — جرّب الاحتياطي"
                      % (platform_ar, entry["route"],
                         entry["detail"]))

    if "youtube" in platforms:
        token = expand(cfg.get("publish", {}).get("youtube_token") or
                       DEFAULT_YOUTUBE_TOKEN_PATH)

        def _yt_attempt(route):
            if route == "api":
                if not os.path.isfile(token):
                    return False, "لا ملف توكن يوتيوب"
                try:
                    return True, publish.upload_youtube(
                        video, yt_title, yt_desc, tags, privacy,
                        schedule, thumbnail=thumb, token=token)
                except publish.PublishError as e:
                    return False, str(e)
            bundle_dir = os.path.join(
                expand(cfg["paths"]["videos_dir"]),
                "publish-%s-youtube"
                % time.strftime("%Y%m%d-%H%M%S"))
            return True, {"bundle": publish.write_youtube_bundle(
                bundle_dir, video, yt_title, yt_desc, tags, privacy,
                schedule, thumbnail=thumb)}

        _route, _value, _log = _routes.run_route_chain(
            ["api", "bundle"], _yt_attempt)
        _route_log_ar("يوتيوب", _log)
        if _route == "api":
            print(i18n_lib.t("publish_yt_done", lang, _value["url"]))
            results["youtube"] = {"state": "published",
                                  "url": _value["url"],
                                  "route": _route, "route_log": _log}
            if schedule:
                print(i18n_lib.t("publish_scheduled_at", lang,
                                 publish.format_schedule(schedule)))
        elif _route == "bundle":
            print(i18n_lib.t("publish_yt_no_creds", lang))
            print(i18n_lib.t("publish_bundle_ready", lang,
                             _value["bundle"]))
            print(i18n_lib.t("publish_yt_auth_hint", lang))
            results["youtube"] = {"state": "bundle",
                                  "bundle": _value["bundle"],
                                  "route": _route, "route_log": _log}
            ok = False
        else:
            results["youtube"] = {"state": "failed",
                                  "error": _log[-1]["detail"],
                                  "route_log": _log}
            ok = False
    if "tiktok" in platforms:
        token = social_lib.load_token("tiktok")

        def _tt_attempt(route):
            if route == "api":
                if not token:
                    return False, "لا توكن تيك توك"
                try:
                    return True, social_lib.upload_tiktok(
                        video, title, caption, token)
                except social_lib.SocialPublishError as e:
                    return False, str(e)
            bundle_dir = os.path.join(
                expand(cfg["paths"]["videos_dir"]),
                "publish-%s-tiktok" % time.strftime("%Y%m%d-%H%M%S"))
            try:
                payload = social_lib.tiktok_init_payload(
                    video, title, caption)
            except social_lib.SocialPublishError as e:
                return False, str(e)
            return True, {"bundle": social_lib.write_social_bundle(
                bundle_dir, "tiktok", video, title, caption, payload)}

        _route, _value, _log = _routes.run_route_chain(
            ["api", "bundle"], _tt_attempt)
        _route_log_ar("تيك توك", _log)
        if _route == "api":
            _norm = social_lib.normalize_result("tiktok", _value)
            print(social_lib.format_result(_norm))
            results["tiktok"] = {"state": "published",
                                 "url": _norm.get("url"),
                                 "route": _route, "route_log": _log}
            print(i18n_lib.t("publish_check_verify_fb", lang))
        elif _route == "bundle":
            print(i18n_lib.t("publish_tiktok_no_token", lang))
            print(i18n_lib.t("publish_bundle_ready", lang,
                             _value["bundle"]))
            print(social_lib.setup_steps("tiktok"))
            results["tiktok"] = {"state": "bundle",
                                 "bundle": _value["bundle"],
                                 "route": _route, "route_log": _log}
            ok = False
        else:
            print(i18n_lib.t("publish_tiktok_failed", lang,
                             _log[-1]["detail"]))
            results["tiktok"] = {"state": "failed",
                                 "error": _log[-1]["detail"],
                                 "route_log": _log}
            ok = False
    if "instagram" in platforms:
        ig_user_id = (cfg.get("publish") or {}).get("instagram_user_id")
        token = social_lib.load_token("instagram")

        def _ig_attempt(route):
            if route == "api":
                if not (token and ig_user_id):
                    return False, "لا توكن/معرّف إنستغرام"
                try:
                    return True, social_lib.upload_instagram(
                        video, title, caption, ig_user_id, token)
                except social_lib.SocialPublishError as e:
                    return False, str(e)
            bundle_dir = os.path.join(
                expand(cfg["paths"]["videos_dir"]),
                "publish-%s-instagram"
                % time.strftime("%Y%m%d-%H%M%S"))
            try:
                payload = social_lib.instagram_reel_payload(
                    video, title, caption, ig_user_id)
            except social_lib.SocialPublishError as e:
                return False, str(e)
            return True, {"bundle": social_lib.write_social_bundle(
                bundle_dir, "instagram", video, title, caption,
                payload, ig_user_id=ig_user_id)}

        _route, _value, _log = _routes.run_route_chain(
            ["api", "bundle"], _ig_attempt)
        _route_log_ar("إنستغرام", _log)
        if _route == "api":
            _norm = social_lib.normalize_result("instagram", _value)
            print(social_lib.format_result(_norm))
            results["instagram"] = {"state": "published",
                                    "url": _norm.get("url"),
                                    "route": _route,
                                    "route_log": _log}
            print(i18n_lib.t("publish_check_verify_ig", lang))
        elif _route == "bundle":
            print(i18n_lib.t("publish_ig_no_token", lang))
            print(i18n_lib.t("publish_bundle_ready", lang,
                             _value["bundle"]))
            print(social_lib.setup_steps("instagram"))
            results["instagram"] = {"state": "bundle",
                                    "bundle": _value["bundle"],
                                    "route": _route,
                                    "route_log": _log}
            ok = False
        else:
            print(i18n_lib.t("publish_ig_failed", lang,
                             _log[-1]["detail"]))
            results["instagram"] = {"state": "failed",
                                    "error": _log[-1]["detail"],
                                    "route_log": _log}
            ok = False
    if ok:
        return _emit_ok(out, {"video": video, "platforms": results,
                              "scheduled": bool(schedule)})
    _failed = [p for p, r in results.items()
               if r.get("state") in ("failed", "bundle")]
    return _emit_err(
        out, "نُشر بعض المنصات فقط (فشل/حزمة يدوية: %s)"
             % ", ".join(_failed),
        hint="راجع نتائج المنصات في الوثيقة؛ والمنصة ذات الحزمة "
             "اليدوية تحتاج رفعًا يدويًا أو توثيقًا",
        code=1)


def cmd_publish_preflight(cfg, video, title, caption, tags=None,
                          ai_voice=False):
    """`publish --preflight`: فحص مسار يوتيوب فقط — صلاحية
    التوكن ثم إنشاء جلسة رفع قابلة للاستئناف، بلا إرسال أي
    بايت من الفيديو وبلا نشر أي شيء. يرجع 0 إن كان المسار
    يعمل من الـVM، و1 مع رسالة عربية (يدوي من YouTube Studio)
    عند فشل SSL أو التوكن. ai_voice يلحق سطر الإفصاح بالوصف
    (ترخيص Supertonic)؛ ويُكتشف من بيان الفيديو تلقائيًا."""
    video = expand(video)
    if not os.path.isfile(video):
        print("ملف الفيديو غير موجود: %s" % video)
        return 1
    if not ai_voice:
        _man = manifest_lib.load_manifest(video)
        if _man and ((_man.get("narration") or {}).get("voice")
                     == "supertonic-M1"):
            ai_voice = True
    token = expand(cfg.get("publish", {}).get("youtube_token") or
                   DEFAULT_YOUTUBE_TOKEN_PATH)
    try:
        yt_title = publish.build_youtube_title(title)
        yt_desc = publish.build_youtube_description(title, caption,
                                                    ai_voice=ai_voice)
    except publish.PublishError as e:
        print("خطأ في بيانات النشر: %s" % e)
        return 1
    tag_list = ([t.strip() for t in tags.split(",") if t.strip()]
                if isinstance(tags, str) else (tags or []))
    try:
        result = publish.youtube_preflight(
            token, yt_title, yt_desc, tag_list,
            os.path.getsize(video))
    except publish.PublishError as e:
        # رسالة الرافع نفسه تبدأ بـ«فحص ما قبل النشر…» أصلًا
        # (فشل SSL/توكن) — تُطبع كما هي بلا بادئة مكررة.
        msg = str(e)
        if "فحص ما قبل النشر" in msg:
            print(msg)
        else:
            print("فحص ما قبل النشر على يوتيوب: فشل — %s" % msg)
        return 1
    print(result.get("report")
          or "فحص ما قبل النشر على يوتيوب: المسار يعمل من الـVM.")
    return 0


def cmd_youtube_auth(cfg, client_secrets=None, token=None):
    """تبادل OAuth ليوتيوب لمرة واحدة (يفتح المتصفح)."""
    venv_python = publish.youtube_venv_python()
    if not venv_python:
        print("بيئة YouTube غير موجودة (.venv-youtube) — شغّل setup.sh أولًا")
        return 1
    secrets = expand(client_secrets or
                     cfg.get("publish", {}).get("youtube_client_secrets")
                     or DEFAULT_CLIENT_SECRETS_PATH)
    from lib import accounts as accounts_lib
    token = expand(token or cfg.get("publish", {}).get("youtube_token")
                   or accounts_lib.DEFAULT_TOKEN_PATH)
    if not os.path.isfile(secrets):
        print("ملف client_secrets غير موجود: %s" % secrets)
        print("أنشئ مشروعًا في Google Cloud Console وفعّل YouTube "
              "Data API v3، ثم حمّل client_secrets.json (انظر README).")
        return 1
    uploader = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "lib", "youtube_upload.py")
    print("سيُفتح المتصفح لتسجيل الدخول بحساب يوتيوب…")
    try:
        proc = subprocess.run(
            [venv_python, "-I", uploader, "auth",
             "--client-secrets", secrets, "--token", token],
            timeout=300)
    except subprocess.TimeoutExpired:
        print("انتهت مهلة تبادل OAuth (300 ثانية) — أعد المحاولة "
              "والمتصفح مفتوح")
        return 1
    return proc.returncode


def cmd_youtube_reauth(cfg, client_secrets=None, token=None):
    """إعادة الموافقة على يوتيوب — نفس تبادل OAuth في
    `youtube-auth`، بأمر موجَّه يطبع الرابط والخطوات.

    لا ينشر التطبيق Production ولا يغيّر مشروع Google Cloud —
    يعيد الموافقة فقط على نفس التطبيق في وضع الاختبار (7 أيام).
    """
    print("إعادة الموافقة على يوتيوب:")
    print("1. سيُفتح المتصفح لتسجيل الدخول بحساب يوتيوب.")
    print("2. وافق على نطاق الرفع (youtube.upload).")
    print("3. التوكن الجديد صالح 7 أيام (وضع الاختبار) — أعد "
          "الموافقة قبل انتهائها بيومين.")
    print("ملاحظة: نشر التطبيق Production خيار منفصل — انظر README "
          "(قسم «توكن يوتيوب: وضع الاختبار») قبل أن تقرره.")
    return cmd_youtube_auth(cfg, client_secrets=client_secrets,
                            token=token)


# ---------------------------------------------------------- long-narration
def _default_voice(cfg):
    """صوت السرد الافتراضي: من الإعداد (narration.voice — يضبطه
    معالج `init`)، وإلا piper (الراوي الرجل). قيمة غير معروفة
    في الإعداد تُعامل كـ piper. (جولة v0.1.43: supertonic-M1
    صوت ثانٍ اختياري مسموح في الإعداد — الافتراضي يبقى piper
    دائمًا.)"""
    voice = (cfg.get("narration") or {}).get("voice") or "piper"
    return voice if voice in ("piper", "gtts", "supertonic-M1", "omar") \
        else "piper"


def _resolve_voice_arg(voice, lang="ar"):
    """حسم --voice (الموجة الأولى — W3): اسم محرك (piper/gtts/
    supertonic-M1) أو اسم موديل Piper من سجل i18n (الاسم الكامل
    مثل en_US-ryan-medium أو الاسم القصير مثل ryan/kareem، مع
    لاحقة .onnx اختيارية). يرجع (engine, model_path_or_None):
    موديل صريح يعني محرك piper ومسار الموديل؛ وبلا --voice يرجع
    (None, None) فيستخدم المستدعي الافتراضي من الإعداد.
    يرفع ValueError برسالة عربية واضحة عند اسم غير معروف أو
    صوت غير ذكوري — الراوي رجل دائمًا (فـen_US-lessac-medium
    الأنثوي مرفوض كاسم غير معروف لأنه خارج سجل الأصوات الرجالية)."""
    if voice is None:
        return None, None
    name = str(voice).strip()
    if name.endswith(".onnx"):
        name = name[:-5]
    if name in ("piper", "gtts", "supertonic-M1", "omar"):
        return name, None
    for key, entry in i18n_lib.PIPER_VOICES.items():
        if name in (entry["model"], entry.get("voice_dir")):
            if entry.get("gender") != "male":
                raise ValueError(
                    "الصوت %s ليس صوت راوٍ رجالي — الراوي رجل دائمًا"
                    % voice)
            return "piper", i18n_lib.voice_model_path(key)
    known = sorted(e["model"] for e in i18n_lib.PIPER_VOICES.values()
                   if e.get("gender") == "male")
    raise ValueError(
        "صوت غير معروف: %s (المسموح: piper أو gtts أو supertonic-M1 "
        "أو موديل Piper رجالي: %s)" % (voice, ", ".join(known)))


def _write_latin_ass_from_project(project, ass_path):
    """اجمع كلمات مسارات مشروع headless (بتوقيتاتها المطلقة) واكتب
    ملف ASS لاتينيًا (LTR، أسفل الصورة فقط) عبر words_to_latin_ass.
    يرجع مسار الملف أو None عند غياب الكلمات أو فشل التوليد
    (fail-open: يُطبع تحذير ولا يفشل الفيديو)."""
    words = []
    for track in (project or {}).get("tracks", []) or []:
        for w in track.get("words") or []:
            try:
                words.append({"w": w["w"],
                              "start": float(w["start"]),
                              "end": float(w["end"])})
            except (KeyError, TypeError, ValueError):
                continue
    if not words:
        return None
    try:
        ass_text, _groups = latin_captions.words_to_latin_ass(words)
    except latin_captions.LatinCaptionError as e:
        print("تحذير: تعذّر توليد الكابشن اللاتيني (%s) — الفيديو سليم"
              % e)
        return None
    try:
        with open(ass_path, "w", encoding="utf-8") as f:
            f.write(ass_text)
    except OSError as e:
        print("تحذير: تعذّرت كتابة الكابشن اللاتيني (%s) — الفيديو سليم"
              % e)
        return None
    return ass_path


def cmd_long_narration(cfg, text, text_file, out_path, gap, atempo,
                       voice="piper", lang="ar"):
    """سرد طويل مقسّم إلى WAV واحد (Piper رجل افتراضيًا؛ أو gTTS).
    lang: لغة السرد (الموجة الأولى — W3) — تُمرَّر إلى synthesize_long
    فيُحسم موديل Piper منها عند غياب model صريح؛ وvoice قد يكون اسم
    موديل Piper رجاليًا (يُحسم عبر _resolve_voice_arg ويغلب lang)."""
    lang = i18n_lib.normalize_lang(lang)
    engine, model_path = _resolve_voice_arg(voice)
    voice = engine or "piper"
    if text_file:
        # إصلاح اختبار اختراق 2026-11-21: ملف نص قادم من ملف فصول
        # JSON كان يقرأ أي ملف على القرص — احصره في مساحة العمل.
        from lib.paths import resolve_inside_workspace
        text_file = resolve_inside_workspace(text_file, "ملف نص السرد")
        with open(text_file, encoding="utf-8") as f:
            text = f.read()
    result = long_narration.synthesize_long(
        text, expand(out_path), gap=gap, atempo=atempo, voice=voice,
        model=model_path, lang=lang)
    print("سرد طويل (%s): %s (%.1f ثانية، %d جملة)"
          % (voice, result["output"], result["duration"],
             len(result["chunks"])))
    return result


def cmd_audiobook(cfg, book, out_dir, voice="piper", resume=False):
    """كتاب صوتي: رواية إلى WAV مسوّى لكل فصل (Piper رجل افتراضيًا).

    book: مسار ملف كتاب ماركداون، أو مجلد ملفات فصول
    (chapter-*.md مرتبة، وإلا كل *.md مرتبة). out_dir: مجلد الإخراج
    (chapter-NN.wav + manifest.json + state.json). resume: الاستئناف
    سلوك افتراضي أصلًا (فصول مكتملة ومتحقق منها تُتخطى)؛ والعلم
    توكيد صريح فقط. لإعادة بناء كاملة: احذف state.json وmanifest.json
    من مجلد الإخراج أولًا. يرجع نتيجة build_audiobook (dict).
    """
    if os.path.isdir(expand(book)):
        book_dir = expand(book)
        chapter_files = sorted(
            str(p) for p in Path(book_dir).glob("chapter-*.md")) or \
            sorted(str(p) for p in Path(book_dir).glob("*.md"))
        if not chapter_files:
            raise audiobook.AudiobookError(
                "مجلد الكتاب بلا ملفات فصول: %s" % book_dir)
        source = chapter_files
    else:
        source = expand(book)
    result = audiobook.build_audiobook(
        source, expand(out_dir), voice=voice)
    done = [c for c in result["chapters"] if c["status"] == "done"]
    skipped = [c for c in done if c.get("skipped")]
    print("كتاب صوتي (%s): %s — %d فصلًا مكتملًا (%d منها مُستأنف)، "
          "%d فاشلًا؛ المانيفست: %s"
          % (result["voice"], result["title"], len(done),
             len(skipped), len(result["failed"]), result["manifest"]))
    for number in result["failed"]:
        entry = next(c for c in result["chapters"]
                     if c["number"] == number)
        print("فشل الفصل %d: %s" % (number, entry.get("error", "")))
    return result


# -------------------------------------------------------------- long-video
PAGE_URL = "https://www.facebook.com/1048148471706586"
DEFAULT_LONG_OUTRO = "اشترك في القناة عشان قصة الجمعة الجاية توصلك"


def _long_video_known_projects():
    """خريطة slug القصة → اسم مشروع OpenMontage (من KNOWN_PROJECTS)."""
    return {slug: project for _, (slug, project) in KNOWN_PROJECTS.items()}


def _stage_project_chapter(cfg, project_name, work_dir, title=None,
                           moral=""):
    """جهّز مشروع OpenMontage وابنِ منه فصلًا (بيان + أصول)."""
    root = expand(cfg["openmontage"]["root"])
    proj_path = openmontage_stage.find_project(root, project_name)
    chapter_dir = os.path.join(work_dir, "staged", project_name)
    os.makedirs(chapter_dir, exist_ok=True)
    manifest = openmontage_stage.stage(
        proj_path, chapter_dir, cfg["video"]["image_clip_seconds"])
    assets_dir = os.path.join(chapter_dir, "assets")
    return long_video.chapter_from_manifest(manifest, assets_dir,
                                            title=title, moral=moral)


def _run_chapter(cfg, run_id, title=None, moral=""):
    """ابنِ فصلًا من مجلد تشغيل سابق (manifest.json + assets/)."""
    runs_dir = expand(cfg["paths"]["runs_dir"])
    run_dir = run_dir_for(runs_dir, run_id)
    manifest_path = os.path.join(run_dir, "manifest.json")
    if not os.path.isfile(manifest_path):
        raise long_video.LongVideoError(
            "لا يوجد بيان في التشغيل: %s" % run_dir)
    with open(manifest_path, encoding="utf-8") as f:
        manifest = json.load(f)
    assets_dir = os.path.join(run_dir, "assets")
    return long_video.chapter_from_manifest(manifest, assets_dir,
                                            title=title, moral=moral)


def _validate_chapters_spec(spec):
    """تحقق من بنية ملف الفصول (L5): كائن، و«chapters» قائمة،
    وكل مدخل كائن فيه «type» من الأنواع المعروفة، والحقول
    المطلوبة لكل نوع موجودة نصًا غير فارغ. يرفع LongVideoError."""
    chapters = spec.get("chapters", [])
    if not isinstance(chapters, list):
        raise long_video.LongVideoError(
            "حقل «chapters» في ملف الفصول يجب أن يكون قائمة")
    required = {"story": "story", "project": "project", "run": "run",
                "chapter-dir": "path", "text": "text"}
    for i, entry in enumerate(chapters):
        if not isinstance(entry, dict):
            raise long_video.LongVideoError(
                "الفصل %d في ملف الفصول ليس كائنًا" % (i + 1))
        kind = entry.get("type")
        if kind not in required:
            raise long_video.LongVideoError(
                "الفصل %d نوعه غير معروف: %s (المسموح: "
                "story/project/run/chapter-dir/text)"
                % (i + 1, kind))
        field = required[kind]
        value = entry.get(field)
        if kind == "text":
            value = value or entry.get("text_file")
        if not isinstance(value, str) or not value.strip():
            raise long_video.LongVideoError(
                "الفصل %d من نوع %s ينقصه الحقل «%s»"
                % (i + 1, kind, field))
        for key in ("title", "moral"):
            if key in entry and not isinstance(entry[key], str):
                raise long_video.LongVideoError(
                    "الفصل %d حقل «%s» يجب أن يكون نصًا" % (i + 1, key))
        if "motion_clips" in entry:
            mc = entry["motion_clips"]
            if not isinstance(mc, list) or not mc or any(
                    not isinstance(x, str) or not x.strip() for x in mc):
                raise long_video.LongVideoError(
                    "الفصل %d حقل «motion_clips» يجب أن يكون قائمة نصوص "
                    "غير فارغة" % (i + 1))
    for key in ("title", "hook", "intro", "outro", "music"):
        if key in spec and not isinstance(spec[key], str):
            raise long_video.LongVideoError(
                "حقل «%s» في ملف الفصول يجب أن يكون نصًا" % key)
    if "motion" in spec:
        if spec["motion"] not in ("clips", "still", "kenburns",
                                  "youtube-long"):
            raise long_video.LongVideoError(
                "حقل «motion» في ملف الفصول غير معروف: %s (المسموح: "
                "clips/still/kenburns/youtube-long)" % spec["motion"])
    for key in ("motion_manifest", "motion_dir"):
        if key in spec and not isinstance(spec[key], str):
            raise long_video.LongVideoError(
                "حقل «%s» في ملف الفصول يجب أن يكون نصًا" % key)


def _attach_motion_clips(ch, entry):
    """انسخ motion_clips من مدخل الفصل إلى قاموس الفصل المُرجَع."""
    if isinstance(entry, dict) and entry.get("motion_clips"):
        ch["motion_clips"] = list(entry["motion_clips"])
    return ch


def _resolve_long_chapter(cfg, entry, work_dir, atempo, index, voice="piper",
                          lang="ar", model=None):
    """حوّل مدخل فصل واحد (من ملف الفصول أو CLI) إلى قاموس فصل.
    lang/model: لغة السرد وموديل Piper الصريح (الموجة الأولى — W3)
    للفصول النصية — تُمرَّران إلى synthesize_long كما هما."""
    if not isinstance(entry, dict):
        raise long_video.LongVideoError("مدخل فصل ليس كائنًا: %r" % (entry,))
    kind = entry.get("type")
    title = entry.get("title")
    moral = entry.get("moral") or ""
    if kind == "story":
        slug = entry.get("story")
        if not isinstance(slug, str) or not slug.strip():
            raise long_video.LongVideoError(
                "فصل story بلا حقل «story»")
        known = _long_video_known_projects()
        if slug in known:
            project = known[slug]
        else:
            # جرّب مشروعًا بنفس اسم القصة قبل الفشل
            root = expand(cfg["openmontage"]["root"])
            try:
                openmontage_stage.find_project(root, slug)
            except (openmontage_stage.StageError, ValueError) as e:
                raise long_video.LongVideoError(
                    "لا يوجد مشروع OpenMontage جاهز لقصة %s (%s) — "
                    "جهّز مشروعها أولًا أو استخدم --chapter-dir"
                    % (slug, e))
            project = slug
        return _attach_motion_clips(
            _stage_project_chapter(cfg, project, work_dir,
                                   title=title, moral=moral), entry)
    if kind == "project":
        proj = entry.get("project")
        if not isinstance(proj, str) or not proj.strip():
            raise long_video.LongVideoError(
                "فصل project بلا حقل «project»")
        return _attach_motion_clips(
            _stage_project_chapter(cfg, proj, work_dir,
                                   title=title, moral=moral), entry)
    if kind == "run":
        run = entry.get("run")
        if not isinstance(run, str) or not run.strip():
            raise long_video.LongVideoError("فصل run بلا حقل «run»")
        return _attach_motion_clips(
            _run_chapter(cfg, run, title=title, moral=moral), entry)
    if kind == "chapter-dir":
        # إصلاح اختبار اختراق 2026-11-21: مجلد فصل خارج مساحة العمل
        # كان يُقرأ وتُكتب فيه ملفات عمل (.long-video) — احصره.
        from lib.paths import resolve_inside_workspace
        if not isinstance(entry.get("path"), str) \
                or not entry.get("path", "").strip():
            raise long_video.LongVideoError(
                "فصل chapter-dir بلا حقل «path»")
        try:
            chapter_path = resolve_inside_workspace(entry["path"],
                                                    "مجلد الفصل")
        except ValueError as e:
            raise long_video.LongVideoError(str(e))
        return _attach_motion_clips(long_video.load_chapter_dir(
            chapter_path,
            work_dir=os.path.join(work_dir, "chapters", "ch%d" % index),
            atempo=atempo, title=title, moral=moral or None), entry)
    if kind == "text":
        from lib.paths import resolve_inside_workspace
        text = entry.get("text")
        if not isinstance(text, (str, type(None))):
            raise long_video.LongVideoError(
                "الفصل النصي حقل «text» يجب أن يكون نصًا")
        if entry.get("text_file"):
            if not isinstance(entry.get("text_file"), str):
                raise long_video.LongVideoError(
                    "الفصل النصي حقل «text_file» يجب أن يكون نصًا")
            try:
                text_path = resolve_inside_workspace(entry["text_file"],
                                                     "ملف نص الفصل")
            except ValueError as e:
                raise long_video.LongVideoError(str(e))
            try:
                with open(text_path, encoding="utf-8") as f:
                    text = f.read()
            except OSError as e:
                raise long_video.LongVideoError(
                    "تعذّرت قراءة ملف نص الفصل: %s" % e)
        if not text or not text.strip():
            raise long_video.LongVideoError(
                "الفصل النصي بلا نص: %s" % (title or "?"))
        raw_images = entry.get("images", [])
        if not isinstance(raw_images, list) or any(
                not isinstance(p, str) for p in raw_images):
            raise long_video.LongVideoError(
                "الفصل النصي حقل «images» يجب أن يكون قائمة نصوص")
        try:
            images = [resolve_inside_workspace(p, "صورة الفصل")
                      for p in raw_images]
            if entry.get("cover"):
                images = [resolve_inside_workspace(entry["cover"],
                                                   "غلاف الفصل")] + images
        except ValueError as e:
            raise long_video.LongVideoError(str(e))
        if not images:
            raise long_video.LongVideoError(
                "الفصل النصي بلا صور (cover أو images): %s" % title)
        wav = os.path.join(work_dir, "narration",
                           "text-chapter-%d.wav" % index)
        os.makedirs(os.path.dirname(wav), exist_ok=True)
        info = long_narration.synthesize_long(text, wav, atempo=atempo,
                                              voice=voice, lang=lang,
                                              model=model)
        return _attach_motion_clips(
            long_video.chapter_from_text(title, text, info, images,
                                         moral=moral), entry)
    raise long_video.LongVideoError(
        "نوع فصل غير معروف: %s (المسموح: story/project/run/"
        "chapter-dir/text)" % kind)


def _loop_music_to_cover(music, total, run_dir):
    """كرّر ملف موسيقى أقصر من الفيديو حتى يغطي مدته.

    نواة headless ترفض مقطعًا صوتيًا أقصر من مدته المطلوبة،
    فالموسيقى القصيرة تُكرَّر (loop) إلى ملف عمل. يرجع المسار المستخدم.
    """
    dur = long_narration.probe_duration(music)
    if dur >= total:
        return music
    looped = os.path.join(run_dir, "music-loop.wav")
    try:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "-1",
                        "-i", music, "-t", str(total), looped],
                       capture_output=True, text=True, errors="replace", timeout=300,
                       check=True)
    except subprocess.CalledProcessError as e:
        raise long_video.LongVideoError(
            "فشل تكرار الموسيقى الخلفية: %s" % (e.stderr or "")[-300:])
    print("الموسيقى الخلفية أقصر من الفيديو (%.1f ث < %.1f ث) — كُرّرت"
          % (dur, total))
    return looped


def _cli_flag_present(flag):
    """هل مُرّر علم CLI صريح (بصيغتي --flag X و--flag=X)؟

    يميّز تمرير --motion صريحًا عن قيمته الافتراضية في argparse،
    حتى يتجاوز العلم مفاتيح ملف الفصول فقط عند تمريره فعلًا.
    """
    return any(a == flag or a.startswith(flag + "=")
               for a in sys.argv[1:])


def cmd_long_video(cfg, args, lang="ar"):
    """فيديو طويل أفقي 1280×720 من عدة فصول (8–12 دقيقة).
    lang: لغة السرد والكابشن (الموجة الأولى) — من --lang الصريح
    في الأمر أو لغة CLI العامة؛ و--voice قد يكون اسم موديل Piper
    رجاليًا (يُحسم عبر _resolve_voice_arg)."""
    lang = i18n_lib.normalize_lang(
        getattr(args, "cmd_lang", None) or lang)
    try:
        _lv_engine, _lv_model = _resolve_voice_arg(
            getattr(args, "voice", None))
    except ValueError as e:
        print(str(e))
        return 2
    runs_dir = expand(cfg["paths"]["runs_dir"])
    run_id, run_dir = new_run(runs_dir, "long-video")
    log = {"run": run_id, "cmd": "long-video",
           "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "steps": {},
           "lang": lang}
    # صوت السرد: --voice الصريح أولًا، وإلا الافتراضي من الإعداد.
    voice = _lv_engine or _default_voice(cfg)
    model_path = _lv_model
    print("تشغيل الفيديو الطويل: %s" % run_id)
    # سجل تشغيل (جولة v0.1.37).
    _lv_settings = run_record.resolve_settings(
        cfg, {"backend": "long-video", "story": "long-video"})
    _lv_settings["voice"] = voice
    run_record.print_settings(_lv_settings)
    _lv_record, _ = run_record.begin_record(
        runs_dir, "long-video", _lv_settings, run_id=run_id)
    try:
        spec = {}
        if args.chapters_file:
            # إصلاح اختبار اختراق 2026-11-22 (L5): ملف فصول
            # مشوَّه كان يتعطل برسائل خام (JSONDecodeError/KeyError/
            # AttributeError) — يُتحقق من البنية كلها هنا ويرفع
            # LongVideoError برسالة عربية قبل أي معالجة.
            try:
                with open(expand(args.chapters_file),
                          encoding="utf-8") as f:
                    spec = json.load(f)
            except (ValueError, OSError) as e:
                raise long_video.LongVideoError(
                    "ملف الفصول غير صالح (%s): %s"
                    % (args.chapters_file, e))
            if not isinstance(spec, dict):
                raise long_video.LongVideoError(
                    "ملف الفصول يجب أن يكون كائن JSON")
            _validate_chapters_spec(spec)
        # --auto-week: قصص الأسبوع من ملف الطابور بدل التجميع اليدوي.
        if getattr(args, "auto_week", False):
            if (args.story or args.project or args.run_id
                    or args.chapter_dir or args.chapter_text
                    or args.chapters_file):
                raise long_video.LongVideoError(
                    "لا يُجمع --auto-week مع مصادر فصول يدوية "
                    "(--story/--project/--run/--chapter-dir/"
                    "--chapter-text/--chapters-file)")
            since = None
            if getattr(args, "since", None):
                try:
                    since = datetime.date.fromisoformat(args.since)
                except ValueError:
                    raise long_video.LongVideoError(
                        "--since بصيغة YYYY-MM-DD (وصل: %s)" % args.since)
            queue_path = _queue_path(
                cfg, getattr(args, "queue_file", None))
            try:
                usable, skipped = autoweek.pick_week_stories(
                    queue_path, cfg, KNOWN_PROJECTS, since=since)
            except autoweek.AutoWeekError as e:
                raise long_video.LongVideoError(str(e))
            print("قصص الأسبوع (%d):" % len(usable))
            for u in usable:
                print("  - %s (%s)" % (u["title"],
                      u["date"].strftime("%Y-%m-%d")))
            for s in skipped:
                print("  تُتخطى: %s — %s" % (s["title"], s["reason"]))
            spec = {"chapters": [
                {"type": u["type"],
                 ("story" if u["type"] == "story" else
                  "project" if u["type"] == "project" else "path"):
                     u["source"], "title": u["title"]}
                for u in usable]}
            if not args.title:
                args.title = "قصص الأسبوع | قصص واقعية"
            if not args.hook:
                args.hook = "قصص الأسبوع كاملة — اسمعهم ورا بعض"
        title = args.title or spec.get("title")
        if not title:
            raise long_video.LongVideoError("عنوان الفيديو الطويل مطلوب")
        hook = args.hook or spec.get("hook") or title
        intro_text = args.intro or spec.get("intro") or hook
        outro_text = args.outro or spec.get("outro") or DEFAULT_LONG_OUTRO
        music = None
        if args.music:
            music = expand(args.music)
        elif spec.get("music"):
            music = expand(spec["music"])
        else:
            # الموسيقى المدمجة افتراضيًا (شوبان — ملكية عامة)؛
            # long_video.default_music في الإعداد يتجاوزها، و"none"
            # تلغيها.
            cfg_music = (cfg.get("long_video") or {}).get("default_music")
            if cfg_music == "none":
                music = None
            elif cfg_music:
                music = expand(cfg_music)
            elif os.path.isfile(DEFAULT_MUSIC):
                music = DEFAULT_MUSIC
                print("الموسيقى الخلفية الافتراضية: %s" % music)
        if music:
            # إصلاح اختبار اختراق 2026-11-21: ملف موسيقى من ملف
            # فصول JSON كان يُقرأ من أي مسار — احصره في مساحة العمل.
            from lib.paths import resolve_inside_workspace
            try:
                music = resolve_inside_workspace(music, "ملف الموسيقى")
            except ValueError as e:
                raise long_video.LongVideoError(str(e))
        entries = list(spec.get("chapters", []))
        for slug in args.story:
            entries.append({"type": "story", "story": slug})
        for proj in args.project:
            entries.append({"type": "project", "project": proj})
        for run in args.run_id:
            entries.append({"type": "run", "run": run})
        for d in args.chapter_dir:
            entries.append({"type": "chapter-dir", "path": d})
        if len(args.text_file) != len(args.chapter_text):
            raise long_video.LongVideoError(
                "عدد --text-file (%d) يجب أن يساوي عدد --chapter-text (%d)"
                % (len(args.text_file), len(args.chapter_text)))
        if args.cover and len(args.cover) != len(args.chapter_text):
            raise long_video.LongVideoError(
                "عدد --cover (%d) يجب أن يساوي عدد --chapter-text (%d)"
                % (len(args.cover), len(args.chapter_text)))
        if args.moral and len(args.moral) != len(args.chapter_text):
            raise long_video.LongVideoError(
                "عدد --moral (%d) يجب أن يساوي عدد --chapter-text (%d)"
                % (len(args.moral), len(args.chapter_text)))
        for i, (ct, tf) in enumerate(zip(args.chapter_text,
                                         args.text_file)):
            entry = {"type": "text", "title": ct, "text_file": tf}
            if args.cover:
                entry["cover"] = args.cover[i]
            if args.moral:
                entry["moral"] = args.moral[i]
            entries.append(entry)
        if not entries:
            raise long_video.LongVideoError(
                "لا توجد فصول — مرّر --story أو --project أو --run أو "
                "--chapter-dir أو --chapter-text أو --chapters-file")
        # 1) الفصول
        chapters = []
        for i, entry in enumerate(entries):
            t0 = time.time()
            ch = _resolve_long_chapter(cfg, entry, run_dir, args.atempo, i,
                                       voice=voice, lang=lang,
                                       model=model_path)
            chapters.append(ch)
            print("فصل %d: %s (%.1f ثانية، %d عبارة)"
                  % (i + 1, ch["title"], ch["duration"],
                     len(ch.get("phrases", []))))
            log["steps"]["chapter-%d" % (i + 1)] = {
                "status": "ok", "seconds": round(time.time() - t0, 1),
                "title": ch["title"], "duration": ch["duration"]}
        # 1أ) تحسين الحركة (--improve-motion، الموجة الأولى — W1):
        # بدّل صور الفصول بمقاطع مولّدة من المانيفست مع إعادة
        # استخدام الإطارات المجمّدة عبر StageCache — بلا توليد GPU
        # هنا (التوليد خارج هذه الدالة). المانيفست من
        # --motion-manifest (أو ملف الفصول)، والمجلد من --motion-dir
        # (أو مجلد المانيفست عند غيابه).
        improved_motion = None
        if getattr(args, "improve_motion", False):
            _im_manifest = getattr(args, "motion_manifest", None) \
                or spec.get("motion_manifest")
            if not _im_manifest:
                raise long_video.LongVideoError(
                    "--improve-motion يحتاج --motion-manifest (مسار "
                    "مانيفست الحركة)")
            _im_dir = getattr(args, "motion_dir", None) \
                or spec.get("motion_dir")
            _im_dir = expand(_im_dir) if _im_dir else os.path.dirname(
                os.path.abspath(expand(_im_manifest)))
            _im_clip = (long_video.YOUTUBE_LONG_IMAGE_SECONDS
                        if (getattr(args, "motion", None) == "youtube-long"
                            or spec.get("motion") == "youtube-long")
                        else None)
            improved_motion = long_video.improve_motion(
                {"title": title, "hook": hook, "chapters": chapters},
                expand(_im_manifest), _im_dir,
                cache=stage_cache_lib.StageCache(), work_dir=run_dir,
                clip_seconds=_im_clip)
            chapters = improved_motion["spec"]["chapters"]
            motion = "clips"
            print("حُسّنت الحركة: أُعيد استخدام %d مقطعًا، ووُلّد %d "
                  "إطارًا مجمّدًا"
                  % (len(improved_motion.get("reused") or []),
                     len(improved_motion.get("generated") or [])))
        # 1ب) مقاطع الحركة (v0.1.44): أعلام CLI تتجاوز مفاتيح ملف
        # الفصول (motion/motion_manifest/motion_dir) عند تمريرها.
        if improved_motion is not None:
            motion = "clips"
        elif _cli_flag_present("--motion"):
            motion = getattr(args, "motion", None) \
                or long_video.FAST_MOTION_DEFAULT
        elif isinstance(spec.get("motion"), str):
            motion = spec["motion"]
        else:
            motion = getattr(args, "motion", None) \
                or long_video.FAST_MOTION_DEFAULT
        motion_manifest = getattr(args, "motion_manifest", None) \
            or spec.get("motion_manifest")
        motion_dir = getattr(args, "motion_dir", None) \
            or spec.get("motion_dir")
        motion_log = {"mode": motion, "warnings": [], "chapters": []}
        if improved_motion is not None:
            motion_log["warnings"].extend(
                improved_motion.get("warnings") or [])
            motion_log["chapters"].extend(
                list((improved_motion.get("report") or {}).get("chapters")
                     or []))
        elif motion in ("clips", "youtube-long"):
            if motion_manifest:
                manifest_path = expand(motion_manifest)
                try:
                    manifest = motion_clips.load_motion_manifest(
                        manifest_path)
                except motion_clips.MotionError as e:
                    raise long_video.LongVideoError(str(e))
                if motion_dir:
                    motion_dir = expand(motion_dir)
                else:
                    motion_dir = os.path.dirname(
                        os.path.abspath(manifest_path))
                freeze_dir = os.path.join(run_dir, "motion-freezes")
                # إيقاع الصور الاحتياطية يتبع الوضع (youtube-long: 2.5ث،
                # clips: 5ث) — يُمرَّر للمحلِّل ليقسّم باقي مدة الفصل
                # والرجوع بلا مقاطع إلى صور متناوبة بدل صورة واحدة
                # متجمدة (إصلاح فجوة 2026-11-24).
                clip_seconds = (
                    long_video.YOUTUBE_LONG_IMAGE_SECONDS
                    if motion == "youtube-long"
                    else motion_clips.IMAGE_CLIP_SECONDS)
                for i, ch in enumerate(chapters):
                    resolved = motion_clips.resolve_chapter_motion(
                        ch, manifest, motion_dir, i + 1,
                        clip_seconds=clip_seconds)
                    ch_warnings = list(resolved["warnings"])
                    segments = []
                    for j, seg in enumerate(resolved["segments"]):
                        if seg["kind"] == "freeze":
                            out_jpg = os.path.join(
                                freeze_dir,
                                "ch%d-%d.jpg" % (i + 1, j))
                            try:
                                motion_clips.extract_last_frame(
                                    seg["src"], out_jpg)
                                segments.append({
                                    "kind": "image", "src": out_jpg,
                                    "duration": seg["duration"]})
                            except motion_clips.MotionError as e:
                                ch_warnings.append(
                                    "تعذّر تجميد آخر إطار للمقطع في "
                                    "الفصل %s (%s) — صورة ثابتة بدلًا منه"
                                    % (ch["title"], e))
                                segments.append({
                                    "kind": "image",
                                    "src": ch["images"][0],
                                    "duration": seg["duration"]})
                        else:
                            segments.append(seg)
                    ch["motion_segments"] = segments
                    ch["motion_report"] = {"mode": resolved["mode"],
                                           "warnings": ch_warnings}
                    motion_log["chapters"].append(
                        {"title": ch["title"], "mode": resolved["mode"],
                         "warnings": ch_warnings})
                    motion_log["warnings"].extend(ch_warnings)
            else:
                msg = ("وضع %s بلا --motion-manifest — كل الفصول "
                       "صور ثابتة بلا Ken Burns" % motion)
                motion_log["warnings"].append(msg)
                for ch in chapters:
                    motion_log["chapters"].append(
                        {"title": ch["title"], "mode": "still",
                         "warnings": [msg]})
        elif motion == "kenburns":
            print("وضع الحركة kenburns: السلوك القديم (Ken Burns) — "
                  "اختياري صريح")
        for w in motion_log["warnings"]:
            print("تحذير حركة: %s" % w)
        log["motion"] = motion_log
        # 2) سرد المقدمة والخاتمة (Piper مقسّم افتراضيًا؛ أو gTTS).
        # عمر الأصلي (2026-12-26): التسجيل المجمّد واحد كامل
        # (الهوك+الجسم+العبرة)، فمقدمة/خاتمة افتراضيتان من نص
        # بلا تسجيل منفصل كانتا تُفشلان التشغيل بعد نجاح الفصل
        # (جريج 25 ديسمبر). بلا --intro/--outro صريحين (أو
        # intro/outro في ملف الفصول) تُتخطيان؛ والصريح يُركَّب
        # كما هو فينجح فقط إن طابق تسجيلًا أصليًا حرفيًا.
        narr_dir = os.path.join(run_dir, "narration")
        os.makedirs(narr_dir, exist_ok=True)
        _explicit_intro = bool(args.intro or spec.get("intro"))
        _explicit_outro = bool(args.outro or spec.get("outro"))
        intro_part = None
        outro_part = None
        if voice != "omar" or _explicit_intro:
            intro_info = long_narration.synthesize_long(
                intro_text, os.path.join(narr_dir, "intro.wav"),
                atempo=args.atempo, voice=voice, lang=lang,
                model=model_path)
            intro_part = {"text": intro_text,
                          "narration": intro_info["output"],
                          "duration": intro_info["duration"]}
        if voice != "omar" or _explicit_outro:
            outro_info = long_narration.synthesize_long(
                outro_text, os.path.join(narr_dir, "outro.wav"),
                atempo=args.atempo, voice=voice, lang=lang,
                model=model_path)
            outro_part = {"text": outro_text,
                          "narration": outro_info["output"],
                          "duration": outro_info["duration"]}
        if intro_part is None or outro_part is None:
            log["intro_outro"] = "skipped-omar-single-recording"
            print("مقدمة/خاتمة بلا سرد منفصل: تسجيل عمر الأصلي "
                  "الواحد الكامل هو الفيديو كله")
        # 3) بناء مشروع headless وريندره أفقيًا
        project, meta = long_video.build_project({
            "title": title, "hook": hook,
            "intro": intro_part,
            "outro": outro_part,
            "chapters": chapters, "music": music,
            "motion": motion,
            "width": 1280, "height": 720,
            "fps": int(cfg["video"]["fps"])})
        if music:
            music = _loop_music_to_cover(
                music, meta["total_duration"], run_dir)
            for track in project["tracks"]:
                if track.get("role") == "background":
                    track["src"] = music
        project_path = os.path.join(run_dir, "long-project.json")
        with open(project_path, "w", encoding="utf-8") as f:
            json.dump(project, f, ensure_ascii=False, indent=2, allow_nan=False)
        out_path = expand(args.out)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)),
                    exist_ok=True)
        # كابشن لاتيني (الموجة الأولى — W5): مع lang="en" يُكتب ملف
        # ASS جانبي من كلمات مسارات المشروع (LTR، أسفل الصورة فقط).
        if lang == "en":
            _ass_path = os.path.splitext(out_path)[0] + "-captions-en.ass"
            _written = _write_latin_ass_from_project(project, _ass_path)
            if _written:
                log["captions_ass"] = _written
                print("كابشن لاتيني (LTR): %s" % _written)
        t0 = time.time()
        editor_path = expand(cfg["headless"]["editor"])
        result = headless_stage.render_project(editor_path, project_path,
                                               out_path, timeout=1800)
        print("صُدّر الفيديو الطويل عبر headless-editor: %s "
              "(%.0f ثانية ريندر، %.1f ميجا)"
              % (result["output"], result["seconds"],
                 result["size_bytes"] / (1024 * 1024)))
        # 4) الشعار فقط (بلا بطاقات اقتباس أبدًا في الفيديو الطويل)
        out = _finish_video(result["output"], not args.no_watermark, None)
        # 4أ) مقروئية الكابشن (جولة v0.1.55): عبارات الفصول
        # بإزاحتها الفعلية (content_start) هي الكابشنات
        # المريندرة — تحذير + تقرير فقط، لا يفشل الفيديو أبدًا؛
        # وتُسجَّل النتيجة في سجل التشغيل وبيان المصدر. أي عطل
        # هنا (بما فيه شكل meta غير متوقع) يُطبع تحذيرًا فقط.
        _lv_readability = None
        try:
            _lv_phrases = []
            for _i, _ch in enumerate(chapters):
                _cs = meta["chapters"][_i].get("content_start") or 0.0
                for _p in _ch.get("phrases") or []:
                    try:
                        _s = _cs + float(_p.get("start") or 0)
                        _e = _cs + float(_p.get("end") or 0)
                    except (TypeError, ValueError):
                        continue
                    _lv_phrases.append({"start": _s, "end": _e,
                                        "text": _p.get("text") or ""})
            _lv_readability = _check_phrases_readability(_lv_phrases)
        except Exception as e:
            print("تحذير: تعذّر فحص مقروئية الكابشن (%s) — "
                  "الفيديو سليم" % e)
            _lv_readability = None
        if _lv_readability is not None:
            log["caption_readability"] = _lv_readability
            _print_readability(_lv_readability)
        # 5) طوابع الفصول ووصف يوتيوب
        base, _ = os.path.splitext(out_path)
        ts_path = base + "-timestamps.txt"
        desc_path = base + "-description.txt"
        with open(ts_path, "w", encoding="utf-8") as f:
            f.write(long_video.format_timestamps(meta))
        with open(desc_path, "w", encoding="utf-8") as f:
            f.write(long_video.build_description(meta, hook, outro_text,
                                                 PAGE_URL))
        total = meta["total_duration"]
        if total < long_video.TARGET_MIN_SECONDS or \
                total > long_video.TARGET_MAX_SECONDS:
            print("تنبيه: مدة الفيديو %.1f ثانية خارج الهدف 8–12 دقيقة"
                  % total)
        log["status"] = "done"
        log["output"] = out
        log["duration"] = total
        log["timestamps"] = ts_path
        log["description"] = desc_path
        print("اكتمل الفيديو الطويل: %s (%.1f ثانية، %d فصول)"
              % (out, total, len(chapters)))
        print("طوابع الفصول: %s" % ts_path)
        print("وصف يوتيوب: %s" % desc_path)
        run_record.finish_record(_lv_record, "done",
                                 outputs=[out, ts_path, desc_path])
        # بيان مصدر (جولة v0.1.37).
        try:
            _lv_scenes = [
                {"scene": i + 1, "title": ch.get("title", ""),
                 "text": ch.get("text", "")[:200]}
                for i, ch in enumerate(chapters)]
            _lv_extra = {"chapters": len(chapters),
                         "motion": motion,
                         "timestamps": ts_path,
                         "description": desc_path}
            if _lv_readability is not None:
                _lv_extra["caption_readability"] = _lv_readability
            _man = manifest_lib.build_manifest(
                out, title=title, hook=hook, moral="",
                source="long-video", scenes=_lv_scenes,
                narration={"voice": voice},
                extra=_lv_extra)
            _mp = manifest_lib.write_manifest(out, _man)
            print("بيان المصدر: %s" % _mp)
        except Exception as e:
            print("تحذير: تعذرت كتابة بيان المصدر (%s) — الفيديو سليم" % e)
    except Exception as e:
        log["status"] = "failed"
        log["error"] = str(e)
        run_record.finish_record(_lv_record, "failed", error=e)
        print("فشل الفيديو الطويل: %s" % e)
        write_log(run_dir, log)
        return 1
    write_log(run_dir, log)
    return 0


# ------------------------------------------------------------- run-queue
def parse_queue(path):
    """يقرأ قصص «في الانتظار» من ملف الطابور بالترتيب.

    يجمع الأسطر المرقّمة `N. **العنوان**` الواقعة تحت قسم «في
    الانتظار» أو قسم «دفعة ثانية» فقط — فالقسم «المنشور» فيه ترقيم
    أيضًا لكنه ليس انتظارًا. يرجع قائمة قواميس
    {"number": int, "title": str, "note": str}.
    """
    import re
    stories = []
    waiting = False
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("## "):
                heading = line.strip()
                waiting = ("في الانتظار" in heading
                           or "دفعة ثانية" in heading)
                continue
            if not waiting:
                continue
            m = re.match(r"\s*(\d+)\.\s+\*\*(.+?)\*\*\s*(?:—\s*(.*))?$",
                         line.strip())
            if m:
                stories.append({"number": int(m.group(1)),
                                "title": m.group(2).strip(),
                                "note": (m.group(3) or "").strip()})
    return stories


def check_story_ready(cfg, story):
    """هل للقصة مشروع OpenMontage جاهز؟ يرجع
    (جاهزة؟، slug القصة، اسم المشروع، سبب التخطي)."""
    known = KNOWN_PROJECTS.get(story["number"])
    if known is None:
        # محاولة أخيرة: عنوان «العنزة» بأي رقم (لو أُعيد ترقيم الطابور)
        if "العنزة" in story["title"]:
            known = ("anza", "anza-part1")
        else:
            return (False, None, None,
                    "يحتاج تجهيز مشروع — لا يوجد مشروع OpenMontage "
                    "مطابق لهذه القصة بعد")
    slug, project = known
    proj_path = os.path.join(expand(cfg["openmontage"]["projects_dir"]),
                             project)
    if not os.path.isdir(proj_path):
        return (False, slug, project,
                "يحتاج تجهيز مشروع — مجلد المشروع غير موجود: %s"
                % proj_path)
    return (True, slug, project, "")


def cmd_run_queue(cfg, limit=None, continue_on_error=False, dry_run=False,
                  allow_fallback=False, out=None):
    """دفعة جماعية من ملف الطابور: القصص الجاهزة تُشغَّل بالتتابع
    عبر cmd_run نفسه؛ بلا مشروع تُتخطى مع تسجيل السبب. النتائج في
    runs/queue-<تاريخ>.json، وتُلحَق خلاصة بتاريخ اليوم في ملف
    الطابور (للتشغيل الحقيقي فقط)."""
    queue_path = _queue_path(cfg)
    if not os.path.isfile(queue_path):
        return _emit_err(
            out, "لا ملف طابور بعد: %s" % queue_path,
            hint="أنشئه بأول قصة: python3 studio.py queue add "
                 "--title \"عنوان\" --text-file <ملف-القصة>، "
                 "أو اعرضه بـ queue list",
            code=1)
    try:
        stories = parse_queue(queue_path)
    except OSError as e:
        return _emit_err(out, "تعذر قراءة ملف الطابور: %s" % e,
                         hint="تأكد من صلاحيات القراءة وسلامة الملف",
                         code=1)
    if limit is not None:
        stories = stories[:limit]
    if not stories:
        return _emit_ok(out, {"queue_file": queue_path, "stories": []})
    print("قصص في الانتظار (أول %d):" % len(stories))
    plan = []
    for s in stories:
        ready, slug, project, reason = check_story_ready(cfg, s)
        plan.append({"number": s["number"], "title": s["title"],
                     "ready": ready, "story": slug, "project": project,
                     "reason": reason})
        print("  %d. %s — %s" % (s["number"], s["title"],
              "جاهزة (مشروع %s)" % project if ready
              else "تُتخطى: %s" % reason))
    if dry_run:
        print("وضع تجريبي — لم يُشغَّل شيء ولم يُكتب أي ملف")
        return _emit_ok(out, {"dry_run": True,
                              "queue_file": queue_path, "plan": plan})
    # بوابة doctor (flow-agent §6.8): أي خطأ أساسي يوقف
    # الدفعة قبل أي إنفاق — بعد التخطيط وقبل التنفيذ.
    _gate_errors = _doctor_gate(cfg)
    if _gate_errors:
        return _emit_err(out, _doctor_gate_error(_gate_errors),
                         hint="أصلح الأخطاء ثم أعد `run-queue`",
                         code=doctor.DOCTOR_FAIL_EXIT)
    runs_dir = expand(cfg["paths"]["runs_dir"])
    os.makedirs(runs_dir, exist_ok=True)
    date = time.strftime("%Y%m%d")
    out_path = os.path.join(runs_dir, "queue-%s.json" % date)
    n = 2
    while os.path.exists(out_path):
        out_path = os.path.join(runs_dir, "queue-%s-%d.json" % (date, n))
        n += 1
    results = {"date": time.strftime("%Y-%m-%d %H:%M:%S"),
               "limit": limit, "stories": []}
    overall = 0
    for item in plan:
        entry = {"number": item["number"], "title": item["title"],
                 "ready": item["ready"], "project": item["project"]}
        if not item["ready"]:
            entry["status"] = "skipped"
            entry["reason"] = item["reason"]
            results["stories"].append(entry)
            continue
        out_video = os.path.join(expand(cfg["paths"]["videos_dir"]),
                                 "%s-queue.mp4" % item["story"])
        t0 = time.time()
        rc = cmd_run(cfg, item["story"], item["project"], out_video,
                     allow_fallback)
        entry["status"] = "done" if rc == 0 else "failed"
        entry["seconds"] = round(time.time() - t0, 1)
        entry["output"] = out_video if rc == 0 else None
        results["stories"].append(entry)
        if rc != 0:
            overall = 1
            print("فشلت قصة %d (%s)" % (item["number"], item["title"]))
            if not continue_on_error:
                print("توقفت الدفعة — استخدم --continue-on-error "
                      "للمتابعة بعد الفشل")
                break
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2, allow_nan=False)
    print("سُجّلت نتائج الدفعة في: %s" % out_path)
    # خلاصة بتاريخ اليوم تُلحق بملف الطابور (سجل زمني مثل باقي أقسامه)
    try:
        with open(queue_path, "a", encoding="utf-8") as f:
            f.write("\n## تحديث run-queue — %s\n\n" % results["date"])
            for e in results["stories"]:
                f.write("- %d. %s — %s%s\n" % (
                    e["number"], e["title"], e["status"],
                    (" (%s)" % e.get("reason", "")) if e["status"]
                    == "skipped" else ""))
    except OSError as e:
        print("تحذير: تعذر إلحاق الخلاصة بملف الطابور: %s" % e)
    if overall == 0:
        return _emit_ok(out, {"queue_file": queue_path,
                              "results_file": out_path,
                              "stories": results["stories"]})
    return _emit_err(out, "فشلت بعض قصص الدفعة — راجع %s" % out_path,
                     hint="راجع نتائج الدفعة في results_file",
                     code=1)


# ------------------------------------------------------------- queue add
def _queue_path(cfg, queue_file=None):
    """مسار ملف الطابور: صريح، أو من الإعداد، أو الافتراضي
    داخل الاستوديو (runs/queue.md) — مسار فارغ في الإعداد لا
    يعني خطأ خامًا للمستخدم الجديد؛ `queue add` ينشئ الملف
    عند أول قصة (تدقيق مستخدم جديد)."""
    raw = queue_file or (cfg.get("paths") or {}).get("queue_file")
    if raw:
        path = expand(raw)
        if not os.path.isabs(path):
            path = os.path.join(STUDIO_DIR, path)
        return path
    return os.path.join(STUDIO_DIR, "runs", "queue.md")


def cmd_queue_list(cfg, queue_file=None, limit=None):
    """اعرض قصص الطابور في الانتظار (قراءة فقط).

    أول queue.DEFAULT_LIST_LIMIT قصة افتراضيًا وأولها
    «التالي» مع حالة المنصات؛ limit=0 يعرض الكل، وحد
    سالب/غير صالح خروج 2 برسالة عربية."""
    if limit is None:
        limit = queue_lib.DEFAULT_LIST_LIMIT
    queue_path = _queue_path(cfg, queue_file)
    if not os.path.isfile(queue_path):
        print("لا ملف طابور بعد (%s) — أنشئه بأول قصة: "
              "python3 studio.py queue add --title \"عنوان القصة\" "
              "--text-file <ملف-القصة>" % queue_path)
        return 0
    try:
        with open(queue_path, encoding="utf-8") as f:
            entries = queue_lib.entries_with_publish(
                f.read(), queue_path)
    except OSError as e:
        print("تعذر قراءة ملف الطابور %s: %s" % (queue_path, e))
        return 1
    if not entries:
        print("الطابور فارغ (%s) — أضف قصة: python3 studio.py "
              "queue add --title \"عنوان\" --text-file <ملف>"
              % queue_path)
        return 0
    try:
        print(queue_lib.format_queue_list(
            entries, limit=limit, queue_path=queue_path))
    except queue_lib.QueueError as e:
        print("حد عرض غير صالح: %s" % e)
        return 2
    return 0


def cmd_queue_add(cfg, title, text_file, parts=1, note=None,
                  queue_file=None):
    """أضف قصة إلى ملف الطابور بسطر واحد (يرفض المكرر).

    يرجع 0 عند النجاح، و1 عند أي رفض (عنوان مكرر/نص فارغ/...).
    """
    queue_path = _queue_path(cfg, queue_file)
    try:
        with open(expand(text_file), encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print("تعذر قراءة ملف نص القصة: %s" % e)
        return 1
    stories_dir = os.path.join(STUDIO_DIR, "queue")
    # توصيل فهرس القصص الدلالي (جولة v0.1.48): يُمرَّر صراحةً —
    # بلا qdrant-client أو Ollama يرجع get_default_index() ‏None
    # فلا فحص (fail-open)؛ وشبه مكرر فوق العتبة يرفضه add_story
    # بـQueueError قبل أي كتابة.
    from lib import story_index as story_index_lib
    _index = story_index_lib.get_default_index()
    try:
        result = queue_lib.add_story(queue_path, title, text, parts=parts,
                                     note=note, stories_dir=stories_dir,
                                     story_index=_index)
    except queue_lib.QueueError as e:
        print("رفضت الإضافة: %s" % e)
        return 1
    except OSError as e:
        print("فشل الكتابة في ملف الطابور: %s" % e)
        return 1
    finally:
        if _index is not None:
            _index.close()
    print("أُضيفت القصة رقم %d إلى الطابور: %s"
          % (result["number"], result["title"]))
    if result["text_file"]:
        print("نص القصة محفوظ في: %s" % result["text_file"])
    if result.get("index_note"):
        print(result["index_note"])
    return 0


def cmd_queue_validate(cfg, queue_file=None):
    """حقّق بنية ملف الطابور (جولة v0.1.37 — مقترح tinker رقم 8).

    قراءة فقط — لا يعدّل الطابور أبدًا. يرجع 0 إن سليم، و1
    مع طباعة المشكلات إن وجدت.
    """
    queue_path = _queue_path(cfg, queue_file)
    if not queue_path or not os.path.isfile(queue_path):
        # بلا ملف طابور بعد (ج5): ليس عطبًا — أخبر المستخدم
        # كيف ينشئه بدل «مشكلات في بنية الطابور».
        print("لا ملف طابور بعد — أنشئه بأول قصة: "
              "python3 studio.py queue add --title \"عنوان القصة\" "
              "--text-file <ملف-القصة>")
        return 0
    ok, issues = queue_check.validate_queue_file(queue_path)
    if ok:
        print("الطابور سليم: %s" % queue_path)
        return 0
    print("مشكلات في بنية الطابور (%d):" % len(issues))
    for issue in issues:
        print("  - %s" % issue)
    return 1


def cmd_queue_import(cfg, text_file, title, queue_file=None, start=None):
    """استورد قصة طويلة من ملف نصي إلى الطابور — مقسَّمة لأجزاء
    ~50–60 ثانية سردًا، كل جزء بموعد مقترح (9:00/20:30 بالتناوب).

    يرجع 0 عند النجاح، و1 عند أي رفض (ملف مفقود/نص فارغ/عنوان
    مكرر)، و2 عند تاريخ بداية غير صالح.
    """
    from lib import queue_import as queue_import_lib
    from lib.paths import resolve_inside_workspace
    queue_path = _queue_path(cfg, queue_file)
    try:
        text_path = resolve_inside_workspace(text_file, "ملف نص القصة")
    except ValueError as e:
        print("ملف قصة غير صالح: %s" % e)
        return 1
    start_date = None
    if start:
        try:
            start_date = datetime.date.fromisoformat(start)
        except ValueError:
            print("تاريخ بداية غير صالح (YYYY-MM-DD): %s" % start)
            return 2
    stories_dir = os.path.join(STUDIO_DIR, "queue")
    try:
        result = queue_import_lib.import_story(
            queue_path, text_path, title, stories_dir=stories_dir,
            start_date=start_date)
    except (ValueError, queue_lib.QueueError) as e:
        print("فشل الاستيراد: %s" % e)
        return 1
    except OSError as e:
        print("فشل الكتابة في ملف الطابور: %s" % e)
        return 1
    print("استُوردت «%s» — %d أجزاء:" % (result["title"],
                                          len(result["parts"])))
    for part in result["parts"]:
        print("  الجزء %d — الطابور #%d — ~%s ثانية — مقترح %s"
              % (part["part"], part["number"], part["seconds"],
                 part["suggested_time"]))
    return 0


# ------------------------------------------------------------------ analyze
def cmd_analyze(cfg, page_id=None, channel_id=None, dna=False,
                video=None, hook=None, subs_dir=None, story_text=None,
                slug=None, reference=None, story=None,
                audio_profile=None):
    """حلّل آخر فيديو منشور بأرقام حقيقية (فيسبوك + يوتيوب).

    يطبع المنصتين جنبًا إلى جنب + 2–3 اقتراحات تحسين مشتقة من
    الأرقام، ويحفظ JSON في runs/analyze-<وقت>.json. أي مصدر لا
    يصل يُطبع «غير معروف» — بلا أرقام مخترعة أبدًا. يرجع 1 فقط
    إن تعذر المصدران معًا.

    مع --dna: تحليل DNA الفيروسي لفيديو واحد (--video) — درجة
    الهوك 0–10 + الإيقاع + الصمت + كثافة الكلمات + حكم مربوط
    بأرقام المنصتين لنفس الفيديو (بمطابقة العنوان).
    """
    if dna:
        return cmd_analyze_dna(cfg, video=video, hook=hook,
                               subs_dir=subs_dir, story_text=story_text,
                               page_id=page_id, channel_id=channel_id,
                               slug=slug, reference=reference,
                               new_story_path=story,
                               audio_profile=audio_profile)
    if audio_profile:
        print("تنبيه: --audio-profile يعمل مع --dna فقط ويُتجاهل")
    page_id = page_id or (cfg.get("publish") or {}).get("page_id")
    channel_id = (channel_id
                  or (cfg.get("publish") or {}).get("youtube_channel_id"))
    _bar = _make_progress("تحليل آخر فيديو", total=3)
    _bar.step("قراءة فيسبوك")
    _raw_sink = {}
    fb = None
    fb_note = None
    fb_bin = publish.find_facebook_bin()
    if not fb_bin:
        fb_note = "facebook-cli غير متاح"
    elif not page_id:
        fb_note = "معرّف الصفحة غير مضبوط (publish.page_id)"
    else:
        fb, fb_note = analyze.fb_last_video(
            fb_bin, page_id, raw_sink=_raw_sink)
    _bar.step("قراءة يوتيوب")
    yt, yt_note = analyze.yt_latest_video(channel_id, raw_sink=_raw_sink)
    # لقطة خام قبل حساب أي ملخص (جولة v0.1.37 — البند 11):
    # الاستجابتان الخام حرفيًا + بصمة + طابع زمني.
    _runs_dir = expand(cfg["paths"]["runs_dir"])
    os.makedirs(_runs_dir, exist_ok=True)
    _snapshot_path = insights.save_snapshot(
        _runs_dir, _raw_sink.get("facebook"), _raw_sink.get("youtube"))
    print("== آخر فيديو منشور — تحليل الأداء ==")
    print("-- فيسبوك --")
    if fb:
        print("المنشور: %s" % (fb["caption"][:80] or fb["object_id"]))
        print("نُشر: %s" % (fb["published_time"] or "غير معروف"))
        print("المشاهدات: %s — التفاعلات: %s — الإعجابات: %s — "
              "التعليقات: %s — المشاركات: %s"
              % (analyze.format_value(fb["views"]),
                 analyze.format_value(fb["engagements"]),
                 analyze.format_value(fb["reactions"]),
                 analyze.format_value(fb["comments"]),
                 analyze.format_value(fb["shares"])))
        if fb_note:
            print("ملاحظة: %s" % fb_note)
    else:
        print("غير معروف — %s" % (fb_note or "تعذرت القراءة"))
    print("-- يوتيوب --")
    if yt:
        print("الفيديو: %s" % (yt["title"] or yt["video_id"]))
        print("رُفع: %s — المدة: %s ثانية"
              % (yt["upload_date"] or "غير معروف",
                 yt["duration"] if yt["duration"] is not None
                 else "غير معروف"))
        print("المشاهدات: %s — الإعجابات: %s — التعليقات: %s"
              % (analyze.format_value(yt["views"]),
                 analyze.format_value(yt["likes"]),
                 analyze.format_value(yt["comments"])))
    else:
        print("غير معروف — %s" % (yt_note or "تعذرت القراءة"))
    print("-- ما يُحسَّن في الفيديو التالي --")
    # توصيل فهرس الفيديوهات (جولة v0.1.48): يُمرَّر صراحةً إلى
    # suggest() مرة واحدة ويُعاد استخدام نتيجته في الطباعة
    _bar.step("اقتراحات التحسين")
    from lib import story_index as story_index_lib
    _index = story_index_lib.get_default_index()
    try:
        _suggestions = analyze.suggest(fb, yt, index=_index)
    finally:
        if _index is not None:
            _index.close()
    for i, tip in enumerate(_suggestions, 1):
        print("%d. %s" % (i, tip))
    runs_dir = expand(cfg["paths"]["runs_dir"])
    os.makedirs(runs_dir, exist_ok=True)
    out_path = os.path.join(
        runs_dir, "analyze-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"date": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "snapshot_file": _snapshot_path,
                   "facebook": fb, "facebook_note": fb_note,
                   "youtube": yt, "youtube_note": yt_note,
                   "suggestions": _suggestions},
                  f, ensure_ascii=False, indent=2, allow_nan=False)
    _bar.done()
    print("حُفظ التحليل في: %s" % out_path)
    print("حُفظت اللقطة الخام في: %s" % _snapshot_path)
    return 0 if (fb is not None or yt is not None) else 1


# ------------------------------------------------------------ analyze-ref
def cmd_analyze_ref(cfg, url, model="small"):
    """تحليل فيديو مرجعي وحفظ JSON في runs/ref-<id>.json.

    تحليل خاص فقط (انظر تنبيه ref_analyzer.COPYRIGHT_NOTICE) —
    بلا إعادة نشر أو توزيع، والصوت المنزّل يُحذف بعد التحليل.
    """
    try:
        result = ref_analyzer.analyze_reference(url, model=model)
    except ref_analyzer.RefError as e:
        print("فشل تحليل الفيديو المرجعي: %s" % e)
        return 1
    runs_dir = expand(cfg["paths"]["runs_dir"])
    os.makedirs(runs_dir, exist_ok=True)
    vid = result["video"].get("id") or "unknown"
    out_path = os.path.join(runs_dir, "ref-%s.json" % vid)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2, allow_nan=False)
    v = result["video"]
    print("الفيديو: %s" % v.get("title"))
    print("المدة: %s ثانية — المشاهدات: %s — الناشر: %s"
          % (v.get("duration_seconds"), v.get("view_count"),
             v.get("uploader")))
    a = result.get("analysis")
    if a:
        print("الهوك (أول 10 ثوانٍ): %s" % a["hook_first_10s"])
        print("سرعة السرد: %s كلمة/دقيقة (%d كلمة)"
              % (a["words_per_minute"], a["word_count"]))
        print("الختام (آخر 10 ثوانٍ): %s%s"
              % (a["ending_last_10s"],
                 " — فيه سؤال" if a["ending_has_question"] else ""))
    print("حُفظ التحليل في: %s" % out_path)
    return 0


# ------------------------------------------------------- analyze --dna
def cmd_analyze_snapshot(cfg):
    """أعد قياس DNA لفيديوهات مجموعة التقييم وقارن بالأساس
    (جولة v0.1.37 — مقترح tinker رقم 5).

    يعيد قياس كل فيديو له ملف محلي (الهوك من المجموعة نفسها،
    والـslug يُشتق من اسم الملف) ويحفظ اللقطة الخام في
    runs/eval-snapshot-<وقت>.json. يرجع 1 إن تغيّر أي مقياس
    عن الأساس (انحدار)، و0 إن طابق الكل.
    """
    from lib import eval_set as eval_set_lib
    try:
        data = eval_set_lib.load_eval_set()
    except (OSError, ValueError) as e:
        print("تعذرت قراءة مجموعة التقييم: %s" % e)
        return 1
    videos = eval_set_lib.eval_videos(data)
    subs_dir = expand("~/workspace/videos/subs")
    runs_dir = expand(cfg["paths"]["runs_dir"])
    os.makedirs(runs_dir, exist_ok=True)
    results = []
    any_change = False
    for entry in videos:
        video_file = entry.get("video_file")
        if not video_file:
            print("- %s: بلا ملف فيديو — يُتخطى (%s)"
                  % (entry["id"],
                     entry.get("video_file_note", "لا ملف على القرص")))
            results.append({"id": entry["id"], "skipped": True,
                            "reason": "no video file"})
            continue
        path = expand(video_file)
        if not os.path.isfile(path):
            print("- %s: ملف الفيديو غير موجود — يُتخطى: %s"
                  % (entry["id"], path))
            results.append({"id": entry["id"], "skipped": True,
                            "reason": "missing file"})
            continue
        try:
            report = dna_lib.analyze_dna(
                path, title=entry.get("title"),
                hook=entry.get("hook"), subs_dir=subs_dir)
        except (dna_lib.DnaError, check_lib.CheckError) as e:
            print("- %s: فشل القياس: %s" % (entry["id"], e))
            results.append({"id": entry["id"], "skipped": True,
                            "reason": str(e)})
            continue
        measured = {
            "hook_score": (report["hook"] or {}).get("total"),
            "duration_seconds": report["duration"],
            "shot_count": report["pacing"]["shot_count"],
            "avg_shot_seconds": report["pacing"]["avg_shot_seconds"],
            "wpm": report["word_density"]["wpm"],
            "silence_ok": report["silence"]["ok"],
        }
        diffs = eval_set_lib.compare_measurement(entry, measured)
        changed = [d for d in diffs if d["changed"]]
        if changed:
            any_change = True
        print("- %s: %s" % (
            entry["id"],
            "مطابق للأساس" if not changed else "تغيّر عن الأساس!"))
        for d in changed:
            print("    %s: %s ← %s" % (d["metric"], d["baseline"],
                                       d["measured"]))
        results.append({"id": entry["id"], "measured": measured,
                        "diffs": diffs})
    out_path = os.path.join(
        runs_dir, "eval-snapshot-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"seed": data.get("seed"),
                   "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "results": results}, f, ensure_ascii=False, indent=2, allow_nan=False)
    print("حُفظت اللقطة في: %s" % out_path)
    return 1 if any_change else 0


def cmd_ab_eval_set(cfg, variants=3, cost_per_video=0):
    """اختبر هوكات بديلة لكل فيديو في مجموعة التقييم وقارن
    بالأساس (جولة v0.1.37 — مقترح tinker رقم 5).

    لكل فيديو: يقترح N هوكًا عبر LLM ويسجّل درجته DNA، ويقول
    إن كان أي بديل يتفوق على درجة أساس المجموعة. لا ينشر
    شيئًا؛ السجل في runs/ab-eval-<وقت>.json.
    """
    from lib import eval_set as eval_set_lib
    try:
        data = eval_set_lib.load_eval_set()
    except (OSError, ValueError) as e:
        print("تعذرت قراءة مجموعة التقييم: %s" % e)
        return 1
    videos = eval_set_lib.eval_videos(data)
    _eval_llm = {}

    def chat_fn(prompt):
        text, _via, _model = _llm_chat(
            cfg, prompt, max_tokens=400, temperature=0.8)
        _eval_llm["via"] = _via
        _eval_llm["model"] = _model
        return text

    runs_dir = expand(cfg["paths"]["runs_dir"])
    os.makedirs(runs_dir, exist_ok=True)
    results = []
    for entry in videos:
        baseline = entry.get("hook_score")
        print("== %s — الأساس: %s/%s =="
              % (entry["title"], baseline, entry.get("hook_max", 9)))
        if baseline is None:
            print("  بلا درجة أساس — يُتخطى")
            results.append({"id": entry["id"], "skipped": True})
            continue
        suggested, src = ab_lib.suggest_hooks_n(
            entry["title"], chat_fn, n=variants)
        print("  الهوكات المقترحة (%s)" % src)
        scored = []
        for h in suggested:
            res = dna_lib.score_hook(h)
            scored.append({"hook": h, "score": res["total"],
                           "verdict": res["verdict"]})
        scored.sort(key=lambda v: v["score"], reverse=True)
        for v in scored:
            print("  - %s — DNA ‏%s/9 (%s)"
                  % (v["hook"], v["score"], v["verdict"]))
        best = scored[0] if scored else None
        beats = bool(best) and best["score"] > baseline
        print("  %s" % ("أفضل بديل يتفوق على الأساس ✓"
                        if beats
                        else "لا بديل يتفوق على الأساس — الأساس باقٍ"))
        results.append({"id": entry["id"], "baseline": baseline,
                        "best": best, "beats_baseline": beats,
                        "variants": scored})
    out_path = os.path.join(
        runs_dir, "ab-eval-%s.json" % time.strftime("%Y%m%d-%H%M%S"))
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump({"seed": data.get("seed"),
                   "created": time.strftime("%Y-%m-%d %H:%M:%S"),
                   "llm_model": _eval_llm.get("model"),
                   "llm_via": _eval_llm.get("via"),
                   "results": results}, f, ensure_ascii=False, indent=2, allow_nan=False)
    print("سُجّل في: %s" % out_path)
    if _eval_llm.get("model"):
        print("النموذج المستخدم: %s (عبر %s)"
              % (_eval_llm["model"], _eval_llm.get("via")))
    return 0


def cmd_analyze_dna(cfg, video=None, hook=None, subs_dir=None,
                    story_text=None, page_id=None, channel_id=None,
                    slug=None, reference=None, new_story_path=None,
                    audio_profile=None):
    """تحليل DNA الفيروسي لفيديو واحد (الجولة 7)."""
    if not video:
        print("تحليل DNA يحتاج --video <ملف mp4>")
        return 2
    page_id = page_id or (cfg.get("publish") or {}).get("page_id")
    channel_id = (channel_id
                  or (cfg.get("publish") or {}).get("youtube_channel_id"))
    title = os.path.splitext(os.path.basename(expand(video)))[0]
    story = None
    if story_text:
        try:
            with open(expand(story_text), encoding="utf-8") as f:
                story = f.read()
        except OSError as e:
            print("تعذرت قراءة ملف نص القصة: %s" % e)
            return 1
    # أرقام المنصتين لنفس الفيديو (بمطابقة العنوان/الهوك) — أي
    # مصدر لا يصل يُطبع «غير معروف» في التقرير.
    fb = yt = None
    needle = (hook or "").strip() or title
    fb_bin = publish.find_facebook_bin()
    if page_id and fb_bin:
        entries, _note = ab_lib.fetch_fb_posts(fb_bin, page_id)
        match = ab_lib.match_variant(entries, needle, "caption")
        if match is not None:
            fb = match
    if channel_id:
        yt_entries, _note = ab_lib.fetch_yt_uploads(channel_id)
        match = ab_lib.match_variant(yt_entries, needle, "title")
        if match is not None:
            yt = match
    try:
        report = dna_lib.analyze_dna(
            expand(video), title=title, hook=hook or None,
            subs_dir=subs_dir, story_text=story, fb=fb, yt=yt,
            slug=slug)
    except dna_lib.DnaError as e:
        print("فشل تحليل DNA: %s" % e)
        return 1
    except check_lib.CheckError as e:
        print("فشل تحليل DNA: %s" % e)
        return 1
    if audio_profile:
        # ملف أداء الصوت (جولة v0.1.38 §2): يُلحق بالتقرير؛
        # وفشله لا يُفشل DNA أبدًا — تحذير ويُكمل.
        try:
            report["audio_profile"] = audio_profile_lib.build_profile(
                expand(audio_profile))
        except Exception as e:
            print("تحذير: تعذر بناء ملف أداء الصوت (%s)" % e)
    print(dna_lib.format_report(report))
    if reference:
        new_story = None
        if new_story_path:
            try:
                with open(expand(new_story_path),
                          encoding="utf-8") as f:
                    new_story = f.read()
            except OSError as e:
                print("تعذرت قراءة ملف نص القصة الجديدة: %s" % e)
                return 1
        try:
            ref_report = dna_lib.analyze_dna(
                expand(reference), title=None, hook=None,
                subs_dir=subs_dir, story_text=story_text, slug=slug)
        except dna_lib.DnaError as e:
            print("فشل تحليل DNA للمرجع: %s" % e)
            return 1
        except check_lib.CheckError as e:
            print("فشل تحليل DNA للمرجع: %s" % e)
            return 1
        print(dna_lib.build_rebuild_proposal(ref_report, new_story))
    runs_dir = expand(cfg["paths"]["runs_dir"])
    out_path = dna_lib.save_report(report, runs_dir)
    print("حُفظ تقرير DNA في: %s" % out_path)
    return 0


# ------------------------------------------------------------------ ideas
def cmd_ideas(cfg, count=5, theme=None, add=None, queue_file=None):
    """ولّد أفكار قصص بأسلوب الصفحة (النموذج أولًا، والبنك
    المحلي بديلًا)، مع منع تكرار أي عنوان في الطابور.
    --add N يضيف الفكرة رقم N إلى الطابور عبر queue add."""
    queue_path = _queue_path(cfg, queue_file)
    _ideas_llm = {}

    def chat_fn(prompt):
        text, _via, _model = _llm_chat(
            cfg, prompt, max_tokens=800, temperature=0.8)
        _ideas_llm["via"] = _via
        _ideas_llm["model"] = _model
        return text

    ideas_list, notes = ideas.generate_ideas(
        queue_path, count=count, theme=theme, chat_fn=chat_fn)
    print(ideas.format_ideas(ideas_list))
    if _ideas_llm.get("model"):
        print("النموذج المستخدم: %s (عبر %s)"
              % (_ideas_llm["model"], _ideas_llm.get("via")))
    for note in notes:
        print("ملاحظة: %s" % note)
    if not ideas_list:
        print("لم تُولَّد أي فكرة — جرّب موضوعًا آخر")
        return 1
    if add is not None:
        if add < 1 or add > len(ideas_list):
            print("رقم الفكرة غير صالح: %d (المتاح 1–%d)"
                  % (add, len(ideas_list)))
            return 2
        idea = ideas_list[add - 1]
        stories_dir = os.path.join(STUDIO_DIR, "queue")
        try:
            result = ideas.add_idea(queue_path, idea, stories_dir)
        except queue_lib.QueueError as e:
            print("رفضت الإضافة: %s" % e)
            return 1
        print("أُضيفت الفكرة رقم %d إلى الطابور: %s"
              % (result["number"], result["title"]))
        print("مسودة النص في: %s" % result["text_file"])
    return 0


# ------------------------------------------------------------------ daily
def cmd_schedule_watch(cfg, post_id, story_slug, slot="morning",
                       moral="", question="", next_part_time=None,
                       execute=False):
    """`schedule --watch`: راقب منشورًا مجدولًا وعلّق أول تعليق
    عند نشره. dry-run افتراضيًا؛ والتنفيذ فقط مع --execute."""
    story = {"moral": moral, "question": question,
             "next_part_time": next_part_time or ""}
    if not execute:
        # الوضع التجريبي لا يحتاج facebook-cli إطلاقًا: خطة
        # ونص التعليق فقط، بلا قراءة وبلا تعليق.
        res = schedule_watch_lib.watch_slot(
            post_id, story, None, None, execute=False, slot=slot)
        print("-- خطة مراقبة (وضع تجريبي — لم يُقرأ المنشور ولم يُعلَّق) --")
        print("المنشور: %s — الموعد: %s" % (res["post_id"], res["slot"]))
        print(res["would_post"])
        return 0
    fb = publish.find_facebook_bin()
    if not fb:
        print("facebook-cli غير متاح في PATH — أكمل الربط أولًا")
        return 1

    def read_fn(pid):
        proc = subprocess.run(
            [fb, "post", "read", "--post-id", str(pid)],
            capture_output=True, text=True, errors="replace", timeout=120)
        if proc.returncode != 0:
            raise publish.PublishError(
                "فشل قراءة حالة المنشور %s (رمز الخروج %d): %s"
                % (pid, proc.returncode,
                   (proc.stderr or proc.stdout or "")[-300:]))
        try:
            data = json.loads(proc.stdout or "")
        except ValueError:
            raise publish.PublishError(
                "مخرجات facebook-cli ليست JSON صالحًا")
        return data  # schedule_watch يستخرج مفتاح "state" منه

    def comment_fn(pid, text):
        proc = publish._run(
            [fb, "post", "comments", "add", "--post-id", str(pid),
             "--text", text],
            "نشر أول تعليق على فيسبوك")
        if proc.returncode != 0:
            raise publish.PublishError(
                "فشل نشر التعليق (رمز الخروج %d): %s"
                % (proc.returncode,
                   (proc.stderr or proc.stdout or "")[-300:]))
        try:
            return json.loads((proc.stdout or "").strip())
        except ValueError:
            return {"comment_id": "غير معروفة"}

    res = schedule_watch_lib.watch_slot(post_id, story, read_fn,
                                        comment_fn, execute=True,
                                        slot=slot,
                                        runs_dir=expand(
                                            cfg["paths"]["runs_dir"]))
    # runs_dir: دلالات المهام المجدولة (v0.1.41 بند 3) — تسجيل
    # الـoccurrence قبل البدء؛ ريستارت بعد البدء يُتخطى لا يُكرر.
    if res.get("ok"):
        print("نُشر أول تعليق على المنشور %s (comment_id: %s)"
              % (res["post_id"], res.get("comment_id", "غير معروفة")))
        return 0
    print(res.get("error") or res.get("message") or "فشل غير معروف")
    return 1


def _print_first_scene_sample(cfg, project):
    """اطبع عيّنة المشهد الأول في dry-run (جولة v0.1.37).

    تجميلية — لا تفشل الخطة أبدًا: مشروع غير جاهز أو خطأ
    قراءة يُطبع سطرًا واحدًا فقط.
    """
    if not project:
        return
    try:
        sample = first_scene.first_scene_sample(cfg, project)
    except Exception as e:  # noqa: BLE001 — العيّنة لا تفشل الخطة
        print("تعذّرت عيّنة المشهد الأول: %s" % e)
        return
    if sample is None:
        print("عيّنة المشهد الأول: المشروع غير جاهز للقراءة")
        return
    print(first_scene.format_sample(sample))
    print("")


def _doctor_gate(cfg):
    """بوابة doctor قبل دفعة الإنتاج (flow-agent §6.8):
    فحوصات doctor السريعة (fast=True — بلا الفحصين البطيئين
    التحذيريين) + فحص الترخيص؛ أي FAIL بمستوى error يوقف
    الدفعة قبل أي إنفاق. يرجع قائمة الأخطاء الأساسية
    (فارغة = البوابة مفتوحة). التحذيرات لا توقف الدفعة."""
    checks = doctor.run_checks(cfg, fast=True)
    checks = checks + [license_lib.doctor_check()]
    return [c for c in checks
            if not c["ok"] and c["level"] == "error"]


def _doctor_gate_error(errors):
    """رسالة إيقاف الدفعة من أخطاء البوابة (عربي واضح)."""
    lines = ["توقفت الدفعة: فحص doctor وجد %d خطأ أساسي — "
             "أصلحها أولًا (`python3 studio.py doctor`):"
             % len(errors)]
    for c in errors:
        lines.append("  - %s — %s" % (c["name"], c["detail"]))
    return "\n".join(lines)


def _queue_gate_ok(cfg):
    """بوابة بنية الطابور لـ`daily` و`batch`: (سليم؟، مشكلات).

    بلا مسار طابور (فارغ) أو بلا ملف بعد = لا بوابة أصلًا —
    الطابور لم يُنشأ بعد لا معطوب (ج5 — 2026-12-07: الافتراضي
    صار `queue_file: ""`)، فيصل المستخدم إلى رسالة
    `plan_daily` الصادقة «لا توجد قصص في الانتظار» بدل
    «بنية الطابور معطوبة». ملف موجود يُفحص كما كان.
    """
    path = _queue_path(cfg)
    if not os.path.isfile(path):
        return True, []
    return queue_check.validate_queue_file(path)


def cmd_daily(cfg, slot=None, execute=False, video=None,
              moral="", question="", queue_file=None,
              auto_approve=False, backend="concat", grade=None,
              use_ai=None, ai_min_score=None, ai_fn=None, out=None):
    """أمر اليوم الواحد: خطة (dry-run افتراضيًا) أو تنفيذ
    كامل مع --execute (إنتاج + فحص + مصغرة + نشر + نص
    أول تعليق). الجولة 7: مسار Veo يحفظ خطة المشاهد ويطلب
    الموافقة على الإنفاق تفاعليًا — إلا مع --auto-approve
    أو في تشغيل غير تفاعلي (كرون).

    هوك وكابشن studio-ai: عند --execute يُفعَّلان من
    cfg["daily_ai"] (افتراضي DEFAULTS مفعَّل) بسياق القناة
    وكاش وحد جودة وfallback يدوي آمن؛ التجريبي بلا إنفاق
    نموذج إلا بـ--ai صريح (use_ai=True)، و--no-ai
    (use_ai=False) أو QISAS_DAILY_AI=0 يوقفانه."""
    if slot is None:
        slot = daily.default_slot()
    if queue_file or ai_min_score is not None:
        cfg = copy.deepcopy(cfg)
        if queue_file:
            cfg["paths"]["queue_file"] = queue_file
        if ai_min_score is not None:
            section = cfg.get("daily_ai")
            if not isinstance(section, dict):
                section = {}
                cfg["daily_ai"] = section
            section["min_score"] = ai_min_score
    if use_ai is not None:
        effective_ai = bool(use_ai)
    elif os.environ.get("QISAS_DAILY_AI", "").strip().lower() \
            in ("0", "false", "no"):
        effective_ai = False
    else:
        # خط الإنتاج اليومي وحده ينفق: --execute + قسم مفعَّل.
        effective_ai = bool(
            execute and daily.ai_config(cfg)["enabled"])
    # بوابة بنية الطابور (جولة v0.1.37): طابور معطوب = لا تخطيط
    # ولا إنتاج — أصلح الطابور أولًا بـ `queue validate`.
    _ok, _issues = _queue_gate_ok(cfg)
    if not _ok:
        return _emit_err(
            out, "بنية الطابور معطوبة — أصلحها أولًا "
                 "(python3 studio.py queue validate):",
            hint="\n".join("  - %s" % i for i in _issues),
            code=1)
    try:
        plan = daily.plan_daily(
            cfg, slot, video=video, moral=moral, question=question,
            ready_fn=lambda s: check_story_ready(cfg, s),
            use_ai=effective_ai, ai_fn=ai_fn)
    except daily.DailyError as e:
        return _emit_err(out, "تعذر التخطيط لليوم: %s" % e,
                         hint="راجع الطابور والمشروع الجاهز",
                         code=1)
    except publish.PublishError as e:
        return _emit_err(out, "خطأ في بيانات النشر: %s" % e,
                         hint="راجع بيانات النشر (العنوان والكابشن)",
                         code=1)
    if not execute:
        print(daily.format_plan(plan))
        if not effective_ai and use_ai is None \
                and daily.ai_config(cfg)["enabled"]:
            print("هوك وكابشن studio-ai سيُولَّدان عند "
                  "--execute بسياق القناة وكاش وحد جودة "
                  "(fallback يدوي عند فشل النموذج) — أو "
                  "عاينهما الآن بـ--ai؛ التجريبي وحده بلا "
                  "إنفاق نموذج.")
        _print_first_scene_sample(cfg, plan.get("project"))
        print("== وضع تجريبي — لم يُنفَّذ شيء "
              "(أضف --execute للتنفيذ) ==")
        return _emit_ok(out, {"slot": slot, "executed": False,
                              "plan": plan})

    def produce_fn(c, slug, project, out_path):
        return cmd_run(c, slug, project, out_path, False,
                       backend=backend, grade=grade)

    def check_fn(v):
        return check_lib.run_checks(v)

    def thumbnail_fn(v, hook, out):
        path, _sec, _lines = thumbnail.make_thumbnail(v, hook, out)
        return path

    def publish_fn(c, v, t, cap, thumb):
        return cmd_publish(c, v, t, cap, thumbnail=thumb,
                           skip_check=True)

    # بوابة doctor (flow-agent §6.8): أي خطأ أساسي يوقف
    # الدفعة قبل أي إنفاق — بعد التخطيط وقبل التنفيذ.
    _gate_errors = _doctor_gate(cfg)
    if _gate_errors:
        return _emit_err(out, _doctor_gate_error(_gate_errors),
                         hint="أصلح الأخطاء ثم أعد `daily --execute`",
                         code=doctor.DOCTOR_FAIL_EXIT)

    try:
        rc, _result = daily.execute_daily(
            cfg, plan, produce_fn, check_fn, thumbnail_fn, publish_fn,
            expand(cfg["paths"]["runs_dir"]), auto_approve=auto_approve,
            record_spend_fn=_record_veo_spend)
    except check_lib.CheckError as e:
        return _emit_err(out, "تعذر فحص الجودة: %s" % e,
                         hint="تأكد أن الفيديو المنتج صالح",
                         code=1)
    if rc == 0:
        return _emit_ok(out, {"slot": slot, "executed": True,
                              "result": _result})
    return _emit_err(out, "فشل تنفيذ خطة اليوم (رمز %d)" % rc,
                     hint="راجع سجل التشغيل في runs/",
                     code=rc if rc in (1, 2, 3, 4, 5, 6, 7, 8, 130)
                     else 1)


# ------------------------------------------------------------------ batch
def cmd_batch(cfg, count=1, source="openmontage", execute=False,
              continue_on_error=False, queue_file=None, from_json=None,
              no_spend=False, no_cache=False, out=None):
    """دفعة جماعية (الجولة 7): القصص التالية من الطابور في
    تشغيل واحد — إنتاج + فحص + مصغرة + سجل. افتراضيًا وضع
    تجريبي (يطبع الخطة بلا تنفيذ)؛ والتنفيذ فقط مع --execute.
    --from-json يبني الخطة من ملف JSON بدل الطابور (ويتخطى
    بوابة بنية الطابور)؛ و--no-spend يحاكي الدفعة كاملة بلا
    أي إنفاق (ويرفض مع --execute)؛ و--no-cache يعطّل إعادة
    استخدام منتجات الريندر."""
    if no_spend and execute:
        return _emit_err(
            out, "لا يجتمع --no-spend مع --execute — اختر أحدهما",
            hint="استخدم --no-spend بلا --execute للمحاكاة",
            code=2)
    if queue_file:
        cfg = copy.deepcopy(cfg)
        cfg["paths"]["queue_file"] = queue_file
    if from_json:
        try:
            plan = batch_lib.plan_batch_from_json(
                cfg, json_path=expand(from_json), source=source,
                ready_fn=lambda s: check_story_ready(cfg, s))
        except batch_lib.BatchError as e:
            return _emit_err(out, "تعذرت خطة الدفعة من JSON: %s" % e,
                             hint="راجع ملف JSON (البنية والقصص)",
                             code=1)
    else:
        # بوابة بنية الطابور (جولة v0.1.37) — انظر cmd_daily.
        _ok, _issues = _queue_gate_ok(cfg)
        if not _ok:
            return _emit_err(
                out, "بنية الطابور معطوبة — أصلحها أولًا "
                     "(python3 studio.py queue validate):",
                hint="\n".join("  - %s" % i for i in _issues),
                code=1)
        try:
            plan = batch_lib.plan_batch(
                cfg, count, source=source,
                ready_fn=lambda s: check_story_ready(cfg, s))
        except batch_lib.BatchError as e:
            return _emit_err(out, "تعذرت خطة الدفعة: %s" % e,
                             hint="راجع الطابور والقصص الجاهزة",
                             code=1)
    if no_spend:
        report = batch_lib.validate_batch(
            cfg, plan, runs_dir=expand(cfg["paths"]["runs_dir"]))
        print(batch_lib.format_no_spend_report(report))
        if report.get("ok"):
            return _emit_ok(out, {"no_spend": True, "plan": plan,
                                  "report": report})
        return _emit_err(out, "محاكاة الدفعة بلا إنفاق: تحقق فاشل",
                         hint="راجع التقرير في report",
                         code=1, human=False)
    if not execute:
        print(batch_lib.format_plan(plan))
        _first_ready = next(
            (s for s in plan.get("stories") or []
             if s.get("ready") and s.get("project")), None)
        if _first_ready is not None:
            _print_first_scene_sample(cfg, _first_ready["project"])
        print("== وضع تجريبي — لم يُنفَّذ شيء "
              "(أضف --execute للتنفيذ) ==")
        return _emit_ok(out, {"executed": False, "plan": plan})

    def produce_fn(c, slug, project, out_path):
        return cmd_run(c, slug, project, out_path, False)

    def check_fn(v):
        return check_lib.run_checks(v)

    def thumbnail_fn(v, hook, out):
        path, _sec, _lines = thumbnail.make_thumbnail(v, hook, out)
        return path

    # بوابة doctor (flow-agent §6.8): أي خطأ أساسي يوقف
    # الدفعة قبل أي إنفاق — بعد التخطيط وقبل التنفيذ.
    _gate_errors = _doctor_gate(cfg)
    if _gate_errors:
        return _emit_err(out, _doctor_gate_error(_gate_errors),
                         hint="أصلح الأخطاء ثم أعد `batch --execute`",
                         code=doctor.DOCTOR_FAIL_EXIT)

    try:
        rc, _result = batch_lib.execute_batch(
            cfg, plan, produce_fn, check_fn, thumbnail_fn,
            expand(cfg["paths"]["runs_dir"]),
            continue_on_error=continue_on_error,
            record_spend_fn=_record_veo_spend,
            use_cache=not no_cache)
    except check_lib.CheckError as e:
        return _emit_err(out, "تعذر فحص الجودة: %s" % e,
                         hint="تأكد أن الفيديو المنتج صالح",
                         code=1)
    if rc == 0:
        return _emit_ok(out, {"executed": True, "result": _result})
    return _emit_err(out, "فشل تنفيذ الدفعة (رمز %d)" % rc,
                     hint="راجع سجل التشغيل في runs/",
                     code=rc if rc in (1, 2, 3, 4, 5, 6, 7, 8, 130)
                     else 1)


# ------------------------------------------------------------- scene-plan
def cmd_scene_plan(cfg, story=None, clips=5, queue_file=None,
                   template=None, template_hero=None,
                   template_situation=None, template_moral=None,
                   lang="ar", template_lang=None):
    """خطة مشاهد Veo مكتوبة لقصة من الطابور (الجولة 7) — تُطبع
    وتُحفظ قبل أي إنفاق، مع فحص السقف. story: رقم القصة في
    الطابور أو جزء من عنوانها. --template يبني الموجهات من
    قالب قصة جاهز (هوك/تصعيد/انقلاب/عبرة) عند غياب نص الطابور.
    template_lang: لغة القالب ar/en (افتراضيًا لغة CLI) —
    تُمرَّر عبر set_template_lang لأن lib/scene_plan.py
    يستدعي build_scene_outline بلا وسيط لغة (يُعاد الضبط
    كما كان بعد البناء)."""
    if story is None:
        print(i18n_lib.t("sceneplan_need_story", lang))
        return 2
    _templates = [t[0] for t in story_templates_lib.list_templates()]
    if template is not None and template not in _templates:
        print(i18n_lib.t("sceneplan_unknown_template", lang, template,
                         ", ".join(_templates)))
        return 2
    eff_template_lang = None
    if template is not None:
        raw = template_lang if template_lang is not None else lang
        try:
            eff_template_lang = story_templates_lib.set_template_lang(raw)
        except ValueError:
            print(i18n_lib.t("sceneplan_template_lang_invalid", lang,
                             raw))
            return 2
    queue_path = _queue_path(cfg, queue_file)
    if not os.path.isfile(queue_path):
        print(i18n_lib.t("sceneplan_queue_missing", lang, queue_path))
        return 1
    try:
        stories = parse_queue(queue_path)
    except OSError as e:
        print(i18n_lib.t("sceneplan_queue_unreadable", lang, e))
        return 1
    target = None
    if str(story).strip().isdigit():
        for s in stories:
            if s["number"] == int(str(story).strip()):
                target = s
                break
    else:
        needle = str(story).strip()
        for s in stories:
            if needle in s["title"]:
                target = s
                break
    if target is None:
        print(i18n_lib.t("sceneplan_no_match", lang, story))
        return 1
    try:
        plan = scene_plan_lib.build_scene_plan(
            cfg, target, clips=clips, template=template,
            template_hero=template_hero,
            template_situation=template_situation,
            template_moral=template_moral)
    except scene_plan_lib.CapError as e:
        print(i18n_lib.t("sceneplan_cap_rejected", lang, e))
        return 1
    except ValueError as e:
        print(i18n_lib.t("sceneplan_invalid", lang, e))
        return 2
    finally:
        if eff_template_lang is not None:
            story_templates_lib.set_template_lang("ar")
    # موجّهات حقيقية لا حشو (تحسينات UX): الحشو «مشهد N من
    # قصة…» يُستبدل بجمل قصة غير مستخدمة من نصها/ملاحظتها،
    # وما لا جملة له علامة نقص صريحة قبل أي إنفاق — نفس
    # مسار daily لا مسار مباشر يمرّر الحشو متنكرًا.
    _story_for_prompts = dict(target)
    _text_path = scene_plan_lib.story_text_path(cfg, target)
    if _text_path:
        try:
            with open(_text_path, encoding="utf-8") as _f:
                _story_for_prompts["text"] = _f.read()
        except OSError:
            pass
    plan = daily.real_scene_prompts(plan, _story_for_prompts)
    print(scene_plan_lib.format_plan(plan))
    out_path = scene_plan_lib.save_plan(
        plan, expand(cfg["paths"]["runs_dir"]))
    print(i18n_lib.t("sceneplan_saved", lang, out_path))
    return 0


# ------------------------------------------- tiktok-auth / instagram-auth
def cmd_social_auth(cfg, platform, token=None):
    """خطوات ربط TikTok/Instagram يدويًا + حفظ التوكن (600).

    بلا --token: يطبع الخطوات فقط. مع --token: يحفظه ولا يعرضه.
    """
    if token:
        try:
            path = social_lib.save_token(platform, token)
        except social_lib.SocialPublishError as e:
            print("فشل حفظ التوكن: %s" % e)
            return 1
        print("حُفظ توكن %s في: %s (صلاحية 600 — لم يُعرض)"
              % (platform, path))
        print("أعد النشر الآن: python3 studio.py publish --video "
              "<ملف> --title \"...\" --platforms %s" % platform)
        return 0
    print(social_lib.setup_steps(platform))
    return 0


# ------------------------------------------- tiktok-bundle / tiktok-status
def cmd_tiktok_bundle(cfg, video, title, caption="", moral="",
                      next_part=False,
                      next_part_time="بكرة 7 مساءً", ai_voice=False,
                      out_dir=None, dry_run=False):
    """ابنِ حزمة رفع TikTok لمهمة متصفح — بلا نشر وبلا شبكة.

    مع --dry-run: يبني الكابشن والخطوات ويطبعهما بلا أي كتابة
    ملفات وبلا فحص الفيديو. بلا --dry-run: يكتب الحزمة
    (metadata.json + caption.txt + steps.txt) في مجلد الحزمة
    ويرجع 0؛ وعند TikTokPublishError يطبع خطأً عربيًا ويرجع 1.
    """
    if dry_run:
        try:
            text = tiktok_lib.build_tiktok_caption(
                title, caption or "", moral=moral, next_part=next_part,
                next_part_time=next_part_time, ai_voice=ai_voice)
        except tiktok_lib.TikTokPublishError as e:
            print("فشل بناء كابشن TikTok: %s" % e)
            return 1
        print("== كابشن TikTok (تجريبي — بلا كتابة ملفات) ==")
        print(text)
        print("عدد حروف الكابشن: %d / %d"
              % (len(text), tiktok_lib.TIKTOK_CAPTION_LIMIT))
        print("== خطوات الرفع (تجريبي — ستُكتب في steps.txt) ==")
        steps_fn = getattr(tiktok_lib, "_browser_task_steps", None)
        if steps_fn is not None:
            print(steps_fn(os.path.abspath(expand(video))))
        else:
            print("1) افتح %s مسجَّلًا باسم @%s."
                  % (tiktok_lib.TIKTOK_UPLOAD_URL,
                     tiktok_lib.TIKTOK_USERNAME_DEFAULT))
            print("2) ارفع الملف: %s"
                  % os.path.abspath(expand(video)))
            print("3) الصق الكابشن أعلاه حرفيًا — بلا إضافة ولا حذف.")
            print("4) الرؤية: عامة (Public)، ثم انشر الفيديو.")
        return 0
    bundle_dir = out_dir or os.path.join(
        expand(cfg["paths"]["videos_dir"]),
        "tiktok-bundle-%s" % time.strftime("%Y%m%d-%H%M%S"))
    try:
        result = tiktok_lib.write_tiktok_bundle(
            bundle_dir, expand(video), title, caption or "",
            moral=moral, next_part=next_part,
            next_part_time=next_part_time, ai_voice=ai_voice)
    except tiktok_lib.TikTokPublishError as e:
        print("فشل بناء حزمة TikTok: %s" % e)
        return 1
    print("حزمة رفع TikTok جاهزة في: %s" % result["bundle_dir"])
    print("عدد حروف الكابشن: %d / %d"
          % (len(result["caption"]), tiktok_lib.TIKTOK_CAPTION_LIMIT))
    print("البيانات: %s" % result["metadata_path"])
    print("الخطوات: %s" % result["steps_path"])
    info = result.get("video_info") or {}
    print("فحص الفيديو: %s (%d بايت)"
          % (info.get("video") or expand(video),
             info.get("size") or 0))
    duration = info.get("duration")
    print("المدة: %s"
          % ("%.1f ثانية" % duration if duration is not None
             else "غير معروفة (تُفحص عند الرفع)"))
    width, height = info.get("width"), info.get("height")
    print("الأبعاد: %s"
          % ("%d×%d" % (width, height) if width and height
             else "غير معروفة (تُفحص عند الرفع)"))
    print("الصوت: %s"
          % ("موجود" if info.get("has_audio") else
             "غير معروف (تُفحص عند الرفع)"
             if info.get("has_audio") is None else "مفقود"))
    print("الرفع عبر مهمة متصفح (بلا نشر من هنا) — الخطوات في steps.txt")
    return 0


def cmd_tiktok_status(cfg):
    """اطبع حالة إعداد TikTok كأسطر عربية (قراءة فقط، بلا شبكة)."""
    st = tiktok_lib.tiktok_status(cfg, studio_dir=STUDIO_DIR)
    print(st["detail"])
    print("الحساب: @%s" % st["username"])
    print("الرابط: %s" % st["profile_url"])
    print("طريقة الرفع: مهمة متصفح (بلا توكن API)")
    print("ربط API: %s" % ("موجود ملف توكن (المسار غير مربوط بعد)"
                            if st["api_linked"] else "غير مربوط"))
    return 0


# ------------------------------------------- tiktok-long (النسخة الطويلة)
def cmd_tiktok_long(cfg, video_a, video_b, title, caption="",
                    moral="", out_dir=None,
                    max_seconds=None, dry_run=False, part_tags=None):
    """ادمج فيديوهين قصيرين في النسخة الطويلة اليومية لـ TikTok
    (65–110 ثانية) + حزمة رفع لمهمة متصفح — بلا نشر وبلا شبكة.

    مع --dry-run: يفحص المدخلين ويطبع مجموع المدتين بلا أي دمج
    وبلا كتابة ملفات. بلا --dry-run: يكتب الحزمة (الفيديو المدمج
    + metadata.json + caption.txt + steps.txt + long.json) في
    مجلد الحزمة ويرجع 0؛ وعند TikTokLongError/TikTokPublishError
    يطبع خطأً عربيًا ويرجع 1.
    """
    max_seconds = (tiktok_long_lib.LONG_MAX_SECONDS
                   if max_seconds is None else max_seconds)
    if dry_run:
        try:
            info_a = tiktok_long_lib.probe_short(expand(video_a))
            info_b = tiktok_long_lib.probe_short(expand(video_b))
        except tiktok_long_lib.TikTokLongError as e:
            print("فشل فحص النسخة الطويلة: %s" % e)
            return 1
        total = info_a["duration"] + info_b["duration"]
        print("المدخل الأول: %.1f ثانية (%s)"
              % (info_a["duration"], info_a["video"]))
        print("المدخل الثاني: %.1f ثانية (%s)"
              % (info_b["duration"], info_b["video"]))
        print("مجموع المدتين: %.1f ثانية (النطاق %.0f–%.0f)"
              % (total, tiktok_long_lib.LONG_MIN_SECONDS, max_seconds))
        if total < tiktok_long_lib.LONG_MIN_SECONDS or \
                total > max_seconds:
            print("المجموع خارج نطاق النسخة الطويلة — اختر زوجًا آخر")
            return 1
        print("الزوج صالح للنسخة الطويلة — بلا دمج في هذا الوضع")
        return 0
    bundle_dir = out_dir or os.path.join(
        expand(cfg["paths"]["videos_dir"]),
        "tiktok-long-%s" % time.strftime("%Y%m%d-%H%M%S"))
    try:
        result = tiktok_long_lib.write_long_bundle(
            bundle_dir, expand(video_a), expand(video_b),
            title, caption or "", moral=moral,
            part_tags=part_tags, max_seconds=max_seconds)
    except (tiktok_long_lib.TikTokLongError,
            tiktok_lib.TikTokPublishError) as e:
        print("فشل بناء النسخة الطويلة: %s" % e)
        return 1
    info = result["video_info"]
    print("النسخة الطويلة جاهزة في: %s" % result["bundle_dir"])
    print("الفيديو المدمج: %s (%.1f ثانية، %d×%d، %d بايت)"
          % (info["video"], info["duration"],
             info["width"], info["height"], info["size"]))
    print("العنوان: %s"
          % tiktok_long_lib.long_title(title))
    print("عدد حروف الكابشن: %d / %d"
          % (len(result["caption"]), tiktok_lib.TIKTOK_CAPTION_LIMIT))
    print("البيانات: %s" % result["metadata_path"])
    print("تفاصيل الدمج: %s" % result["long_path"])
    print("الخطوات: %s" % result["steps_path"])
    print("الرفع عبر مهمة متصفح (بلا نشر من هنا) — الخطوات في steps.txt")
    return 0


# ---------------------------------------------------------------------- ab
def _cmd_ab_variants(cfg, video, hook_a, hook_b, title, out_dir,
                     cost_per_video, variants, engine="fast",
                     balance_units=None, ledger_entries=None):
    """اختبار A/B بعدة نسخ (≥3): اقتراح N هوكًا + نسخ مرتبة
    بدرجة DNA + الفائز (الأعلى درجة)."""
    runs_dir = expand(out_dir or cfg["paths"]["runs_dir"])
    _ab_llm = {}

    def chat_fn(prompt):
        text, _via, _model = _llm_chat(
            cfg, prompt, max_tokens=400, temperature=0.8)
        _ab_llm["via"] = _via
        _ab_llm["model"] = _model
        return text

    hooks = [h for h in (hook_a, hook_b) if h]
    if len(hooks) < variants:
        suggested, src = ab_lib.suggest_hooks_n(
            title or os.path.basename(video), chat_fn, n=variants)
        for h in suggested:
            if h not in hooks:
                hooks.append(h)
            if len(hooks) >= variants:
                break
        print("الهوكات المقترحة (%s)" % src)
    try:
        record = ab_lib.create_ab_variants(
            expand(video), hooks[:variants], runs_dir, title=title,
            cost_per_video=cost_per_video,
            llm_model=_ab_llm.get("model"), engine=engine,
            balance_units=balance_units,
            ledger_entries=ledger_entries)
    except (ValueError, thumbnail.ThumbnailError) as e:
        print("فشل اختبار A/B: %s" % e)
        return 1
    print("== نسخ اختبار A/B (مرتبة بدرجة DNA) ==")
    for i, v in enumerate(record["variants"], 1):
        mark = " ★ الفائز" if v["hook"] == record["best"] else ""
        print("%d) %s — DNA ‏%s/%s (%s)%s"
              % (i, v["hook"], v["dna_score"], v["dna_max"],
                 v["dna_verdict"], mark))
        print("   المصغرة: %s" % v["thumb"])
        if v.get("cost_estimate"):
            print("   التكلفة: %s"
                  % ab_lib.format_variant_cost(v["cost_estimate"]))
    cost = record.get("cost_estimate_units") or {}
    if cost:
        print("تقدير التكلفة (وحدات Veo): لكل نسخة %s — المجموع %s"
              % (cost_per_video, cost.get("total")))
    print("الفائز (أعلى درجة DNA): %s" % record["best"])
    print("سُجّل في: %s" % record["record_path"])
    print(ab_lib.AB_NOTE)
    print("انشر كل نسخة بعنوانها (هوكها) ثم قارن بـ:")
    print("  python3 studio.py ab-results --ab-file %s"
          % record["record_path"])
    return 0


def cmd_ab(cfg, video, hook_a=None, hook_b=None, title=None,
           out_dir=None, cost_per_video=0, variants=3, engine="fast",
           balance_units=None, ledger_entries=None):
    """اختبار A/B: هوكان ومصغرتان لفيديو واحد + سجل الزوج.

    cost_per_video: تقدير وحدات Veo لإنتاج كل بديل من جديد
    (الافتراضي 0 — نفس الفيديو، هوك+مصغرة فقط؛ وتوليد جديد
    كامل = 120 وحدة).
    variants: عدد نسخ الهوك (افتراضي 3؛ 2 = السلوك السابق
    بهوكين فقط عبر create_ab).
    engine: محرك Veo للتقدير (fast ‏20 وحدة/مقطع أو lite ‏10؛
    بعد تقاعد Fast في 5 ديسمبر مرّر lite).
    """
    if isinstance(variants, bool) or not isinstance(variants, int) \
            or variants < 2:
        print("عدد النسخ يجب أن يكون عددًا صحيحًا ≥ 2")
        return 2
    if variants != 2:
        return _cmd_ab_variants(cfg, video, hook_a, hook_b, title,
                                out_dir, cost_per_video, variants,
                                engine=engine,
                                balance_units=balance_units,
                                ledger_entries=ledger_entries)
    runs_dir = expand(out_dir or cfg["paths"]["runs_dir"])
    _ab2_llm = {}
    if not hook_a or not hook_b:

        def chat_fn(prompt):
            text, _via, _model = _llm_chat(
                cfg, prompt, max_tokens=200, temperature=0.8)
            _ab2_llm["via"] = _via
            _ab2_llm["model"] = _model
            return text

        # توصيل فهرس الفيديوهات (جولة v0.1.48): يُمرَّر صراحةً؛
        # وبلا qdrant-client أو Ollama يُحذف «أقرب فيديو سابق»
        # بصمت (fail-open).
        from lib import story_index as story_index_lib
        _index = story_index_lib.get_default_index()
        try:
            _hooks = ab_lib.suggest_hooks(
                title or os.path.basename(video), chat_fn, index=_index)
        finally:
            if _index is not None:
                _index.close()
        sug_a, sug_b, src = _hooks
        hook_a = hook_a or sug_a
        hook_b = hook_b or sug_b
        print("الهوكان المقترحان (%s)" % src)
        _nv = getattr(_hooks, "nearest_video", None)
        if _nv:
            print("أقرب فيديو سابق: «%s» (%s — تشابه %.2f)"
                  % (_nv.get("hook") or _nv.get("title") or "؟",
                     _nv.get("title") or "بلا عنوان",
                     _nv.get("similarity") or 0.0))
    try:
        record = ab_lib.create_ab(expand(video), hook_a, hook_b,
                                  runs_dir, title=title,
                                  cost_per_video=cost_per_video,
                                  llm_model=_ab2_llm.get("model"),
                                  engine=engine,
                                  balance_units=balance_units,
                                  ledger_entries=ledger_entries)
    except (ValueError, thumbnail.ThumbnailError) as e:
        print("فشل اختبار A/B: %s" % e)
        return 1
    print("نسخة أ — الهوك: %s" % record["hook_a"])
    print("  المصغرة: %s" % record["thumb_a"])
    print("نسخة ب — الهوك: %s" % record["hook_b"])
    print("  المصغرة: %s" % record["thumb_b"])
    cost = record.get("cost_estimate_units") or {}
    if cost:
        print("تقدير التكلفة (وحدات Veo): أ %s — ب %s — المجموع %s"
              % (cost.get("variant_a"), cost.get("variant_b"),
                 cost.get("total")))
    _ests = record.get("cost_estimates") or {}
    for _label, _key in (("أ", "variant_a"), ("ب", "variant_b")):
        _est = _ests.get(_key)
        if _est:
            print("  تكلفة النسخة %s: %s"
                  % (_label, ab_lib.format_variant_cost(_est)))
    print("سُجّل الزوج في: %s" % record["record_path"])
    print(ab_lib.AB_NOTE)
    print("انشر كل نسخة بعنوانها (هوكها) ثم قارن بـ:")
    print("  python3 studio.py ab-results --ab-file %s"
          % record["record_path"])
    return 0


def cmd_ab_results(cfg, ab_file=None):
    """قارن مشاهدات نسختي اختبار A/B (فيسبوك + يوتيوب)."""
    runs_dir = expand(cfg["paths"]["runs_dir"])
    if ab_file:
        path = expand(ab_file)
    else:
        candidates = sorted(
            Path(runs_dir).glob("ab-*/ab-*.json"))
        path = str(candidates[-1]) if candidates else None
    if not path or not os.path.isfile(path):
        print("لا يوجد سجل اختبار A/B — أنشئ واحدًا أولًا "
              "بـ studio.py ab")
        return 1
    with open(path, encoding="utf-8") as f:
        record = json.load(f)
    record["record_path"] = path
    page_id = (cfg.get("publish") or {}).get("page_id")
    channel_id = (cfg.get("publish") or {}).get("youtube_channel_id")
    fb_bin = publish.find_facebook_bin()
    if not page_id:
        fb_entries, fb_note = [], "معرّف الصفحة غير مضبوط"
    elif not fb_bin:
        fb_entries, fb_note = [], "facebook-cli غير متاح"
    else:
        fb_entries, fb_note = ab_lib.fetch_fb_posts(fb_bin, page_id)
    yt_entries, yt_note = ab_lib.fetch_yt_uploads(channel_id)
    if fb_note:
        print("فيسبوك: %s" % fb_note)
    if yt_note:
        print("يوتيوب: %s" % yt_note)
    comparison = ab_lib.compare_ab(record, fb_entries, yt_entries)
    print(ab_lib.format_comparison(record, comparison))
    return 0


# ------------------------------------------------------- update + backup
def cmd_update(cfg, dry_run=False,
               repo="aalhdydy550-ui/qisas-studio", branch="main"):
    """جلب آخر إصدار من GitHub وتطبيق الملفات المتغيرة فقط،
    مع نسخة احتياطية أولًا؛ والملفات المحمية لا تُمسّ أبدًا."""
    try:
        tree = update_backup.fetch_tree(repo, branch)
    except update_backup.UpdateError as e:
        print("فشل جلب الشجرة البعيدة: %s" % e)
        return 1
    changes = update_backup.plan_update(STUDIO_DIR, tree)
    if not changes:
        print("المشروع محدَّث بالفعل — لا ملفات متغيرة")
        return 0
    print("ملفات ستتغير (%d):" % len(changes))
    for change in changes:
        print("  %s %s" % ("+" if change["action"] == "add" else "~",
                           change["path"]))
    if dry_run:
        print("وضع تجريبي — لم يُكتب شيء")
        return 0

    def fetch_fn(path):
        return update_backup.fetch_file_raw(repo, branch, path)

    def backup_fn(paths):
        zip_path, _inc, _miss = update_backup.make_backup(
            STUDIO_DIR, cfg)
        print("نسخة احتياطية قبل التحديث: %s" % zip_path)
        # إصلاح اختبار اختراق 2026-11-22 (M5): نسخة ثانية من
        # الملفات المتغيرة نفسها (ومنها الكود) للتراجع منها
        # بأمر `restore --file <zip>`.
        pre_path, pre_inc = update_backup.make_pre_update_backup(
            STUDIO_DIR, paths)
        if pre_path:
            print("نسخة الملفات المتغيرة قبل التحديث: %s (%d ملفًا)"
                  % (pre_path, len(pre_inc)))

    try:
        # إصلاح اختبار اختراق 2026-11-22 (H1): تُمرَّر بصمات
        # الشجرة فيُتحقق من كل محتوى منزَّل قبل أي كتابة.
        written = update_backup.apply_update(
            STUDIO_DIR, changes, fetch_fn, backup_fn, tree=tree)
    except update_backup.UpdateError as e:
        print("فشل التحديث: %s" % e)
        return 1
    print("طُبّق %d ملفًا" % len(written))
    print("أعد تشغيل الاختبارات: "
          "python3 -m unittest discover -s tests")
    return 0


def cmd_restore(cfg, backup_file):
    """استعد ملفات من نسخة «قبل التحديث» (zip).

    التراجع الصريح من تحديث فاسد (إصلاح اختبار اختراق
    2026-11-22، M5): `studio.py restore --file
    backups/pre-update-....zip`. ملف النسخة يجب أن يكون داخل
    مجلد المشروع، والملفات المحمية لا تُستعاد أبدًا.
    """
    try:
        from lib.paths import resolve_inside
        path = resolve_inside(STUDIO_DIR, expand(backup_file),
                              "ملف النسخة الاحتياطية")
    except ValueError as e:
        print("ملف نسخة غير صالح: %s" % e)
        return 1
    try:
        restored = update_backup.restore_backup(path, STUDIO_DIR)
    except update_backup.UpdateError as e:
        print("فشلت الاستعادة: %s" % e)
        return 1
    print("استُعيد %d ملفًا من %s" % (len(restored), path))
    for name in restored:
        print("  %s" % name)
    print("أعد تشغيل الاختبارات: "
          "python3 -m unittest discover -s tests")
    return 0


def cmd_restore_backup(cfg, backup_file, dry_run=False, yes=False):
    """استرجع الإعداد والطابور وطلبات العملاء من نسخة `backup` (zip).

    أمان إلزامي: (1) كل مدخل يُفحص قبل أي كتابة — لا أسرار أبدًا
    (توكن يوتيوب/client_secrets/.env/مفاتيح تُرفض وتُلغي العملية
    كلها)؛ (2) نسخة احتياطية من الحالة الحالية تُؤخذ أولًا
    تلقائيًا، وإن تعذّرت أُلغيت الاستعادة؛ (3) تأكيد صريح قبل
    الكتابة فوق الملفات ما لم يُمرَّر --yes. --dry-run يعرض
    الخطة فقط بلا كتابة وبلا نسخة أمان.
    """
    try:
        from lib.paths import resolve_inside
        path = resolve_inside(STUDIO_DIR, expand(backup_file),
                              "ملف النسخة الاحتياطية")
    except ValueError as e:
        print("ملف نسخة غير صالح: %s" % e)
        return 1
    try:
        plan = update_backup.plan_user_restore(path, STUDIO_DIR)
    except update_backup.UpdateError as e:
        print("فشلت الاستعادة: %s" % e)
        return 1
    print("ستُستعاد %d ملفًا من %s:" % (len(plan["restorable"]), path))
    for name in plan["restorable"]:
        print("  %s" % name)
    if plan["skipped"]:
        print("تُتخطى (%d): %s" % (len(plan["skipped"]),
                                    ", ".join(plan["skipped"])))
    if dry_run:
        print("وضع تجريبي — لم يُكتب شيء، ولم تُؤخذ نسخة احتياطية")
        return 0
    if not yes:
        answer = input("ستُكتب فوق الملفات الحالية. اكتب «نعم» "
                       "للتأكيد: ").strip().lower()
        if answer not in ("نعم", "yes", "y"):
            print("أُلغيت الاستعادة — لم يتغير شيء")
            return 1
    try:
        safety, _inc, _miss = update_backup.make_backup(STUDIO_DIR, cfg)
    except update_backup.UpdateError as e:
        print("تعذّرت نسخة الأمان من الحالة الحالية — أُلغيت "
              "الاستعادة: %s" % e)
        return 1
    print("نسخة أمان من الحالة الحالية: %s" % safety)
    try:
        restored = update_backup.apply_user_restore(
            path, STUDIO_DIR, plan)
    except (update_backup.UpdateError, OSError) as e:
        print("فشلت الاستعادة أثناء الكتابة: %s" % e)
        print("الحالة السابقة محفوظة في: %s" % safety)
        return 1
    print("استُعيد %d ملفًا:" % len(restored))
    for name in restored:
        print("  %s" % name)
    print("نسخة الأمان: %s" % safety)
    return 0


def cmd_backup(cfg, out_dir=None, keep=None):
    """نسخة احتياطية zip: الإعداد + الطابور + طلبات العملاء +
    سجلات التشغيل."""
    try:
        zip_path, included, missing = update_backup.make_backup(
            STUDIO_DIR, cfg,
            out_dir=expand(out_dir) if out_dir else None,
            keep=(keep if keep is not None
                  else update_backup.BACKUP_KEEP))
    except update_backup.UpdateError as e:
        print("فشل النسخ الاحتياطي: %s" % e)
        return 1
    print("نسخة احتياطية: %s (%d ملفًا)"
          % (zip_path, len(included)))
    for name in included:
        print("  %s" % name)
    if missing:
        print("مفقود (لم يُضمَّن): %s" % ", ".join(missing))
    return 0


# ----------------------------------------------------------------- balance
def _record_veo_spend(units):
    """سجّل إنفاق Veo فعليًا: اخصم من config.yaml واختم الوقت
    (الجولة 8). تحذير فقط عند التعذر — لا يُفشل التشغيل.
    يرجع الرصيد الجديد أو None."""
    config_path = os.path.join(STUDIO_DIR, "config.yaml")
    try:
        new_balance = balance_lib.record_veo_spend(config_path, units)
    except (ValueError, OSError) as e:
        print("تحذير: تعذر تسجيل إنفاق Veo (%d وحدة): %s"
              % (units, e))
        return None
    if new_balance is None:
        print("تحذير: لا رصيد مسجَّل في config.yaml — لم يُخصم "
              "إنفاق Veo (%d وحدة)؛ حدّث الرصيد بـ "
              "`balance --set N`." % units)
    else:
        print("سُجّل إنفاق Veo: %d وحدة — الرصيد المسجَّل الآن "
              "%d وحدة." % (units, new_balance))
    return new_balance


def _save_veo_balance(balance_units, stamp):
    """احفظ رصيد Veo + وقت تحديثه في config.yaml بتعديل نصي.

    تعديل نصي (لا إعادة كتابة YAML) حتى تبقى تعليقات الملف.
    يرجع True عند النجاح. يُنشئ config.yaml الغائب أولًا
    (ج3 — 2026-12-07: المسار القديم `balance --balance N` كان
    يفشل بالسبب نفسه).
    """
    import re
    config_path = os.path.join(STUDIO_DIR, "config.yaml")
    balance_lib.ensure_config_file(config_path)
    with open(config_path, encoding="utf-8") as f:
        text = f.read()
    bal_line = "  balance_units: %d" % balance_units
    stamp_line = "  updated_at: %s" % stamp
    m = re.search(r"(?m)^veo:\n((?:  .*\n)*)", text)
    if not m or not m.group(1):
        if m:
            text = text[:m.end()] + bal_line + "\n" + stamp_line + "\n" \
                + text[m.end():]
        else:
            text = text.rstrip("\n") + "\n\nveo:\n" + bal_line + \
                "\n" + stamp_line + "\n"
    else:
        section = m.group(1)
        section = re.sub(r"(?m)^  balance_units:.*$",
                         bal_line, section)
        if "balance_units:" not in section:
            section = bal_line + "\n" + section
        section = re.sub(r"(?m)^  updated_at:.*$",
                         stamp_line, section)
        if "updated_at:" not in section:
            section += stamp_line + "\n"
        text = text[:m.start(1)] + section + text[m.end(1):]
    tmp = config_path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, config_path)
    return True


def cmd_balance(cfg, balance=None, renew=None, cost_min=None,
                cost_max=None, record=None, video=None, clips=None,
                history_flag=False, cap=None, config_path=None,
                set_balance=None):
    """توقع رصيد Veo بالأيام — من الرصيد المسجَّل في الإعداد
    (ليس حيًا من API).

    --record N --video NAME يسجّل إنفاقًا فعليًا بعد توليد في
    Flow في runs/cost-ledger.jsonl؛ و--history يعرض السجل.
    --cap N يضبط سقف الإنفاق لكل توليد Veo (فيديو واحد) في
    config.yaml؛ و--cap 0 يلغي السقف.
    --set N (الجولة 8) يضبط الرصيد المسجَّل مع ختم وقت التحديث
    بتوقيت القاهرة الآن.
    """
    if cap is not None:
        if isinstance(cap, bool) or not isinstance(cap, int) \
                or cap < 0:
            print("سقف غير صالح: %s (المسموح: عدد صحيح ≥ 0 — و0 "
                  "يلغي السقف)" % (cap,))
            return 2
        path = config_path or os.path.join(STUDIO_DIR, "config.yaml")
        try:
            if cap == 0:
                balance_lib.remove_veo_key("cap_units", path)
                print("أُلغي سقف الإنفاق (بلا سقف الآن).")
            else:
                balance_lib.save_veo_value("cap_units", cap, path)
                print("حُفظ سقف الإنفاق (%d وحدة لكل توليد Veo) في "
                      "config.yaml." % cap)
        except (ValueError, OSError) as e:
            print("فشل حفظ السقف: %s" % e)
            return 1
        veo = dict(cfg.get("veo") or {})
        if cap == 0:
            veo.pop("cap_units", None)
        else:
            veo["cap_units"] = cap
        cfg = dict(cfg)
        cfg["veo"] = veo
    if record is not None:
        from lib import cost_ledger
        try:
            entry = cost_ledger.record(STUDIO_DIR, record, video,
                                       clips=clips)
        except ValueError as e:
            print("سجل التكاليف: %s" % e)
            return 2
        print("سُجّل إنفاق %d وحدة — %s (%s)"
              % (entry["units"], entry["video"], entry["date"]))
        return 0
    if history_flag:
        from lib import cost_ledger
        print(cost_ledger.format_history(
            cost_ledger.history(STUDIO_DIR)))
        return 0
    veo = cfg.get("veo") or {}
    bal = (balance if balance is not None
           else veo.get("balance_units", balance_lib.DEFAULT_BALANCE))
    ren = renew or veo.get("renews", balance_lib.DEFAULT_RENEWS)
    cmin = (cost_min if cost_min is not None
            else veo.get("daily_cost_min", balance_lib.DEFAULT_COST_MIN))
    cmax = (cost_max if cost_max is not None
            else veo.get("daily_cost_max", balance_lib.DEFAULT_COST_MAX))
    if balance is not None:
        # الجولة 6: احفظ الرصيد الجديد + وقت تحديثه في config.yaml.
        stamp = balance_lib.now_iso()
        _save_veo_balance(balance, stamp)
        veo = dict(veo)
        veo["balance_units"] = balance
        veo["updated_at"] = stamp
        print("حُفظ الرصيد الجديد (%d وحدة) في config.yaml مع وقت "
              "التحديث." % balance)
    if set_balance is not None:
        # الجولة 8: ضبط الرصيد المسجَّل + ختم وقت القاهرة الآن.
        if isinstance(set_balance, bool) \
                or not isinstance(set_balance, int) or set_balance < 0:
            print("رصيد غير صالح: %s (المسموح: عدد صحيح ≥ 0)"
                  % (set_balance,))
            return 2
        path = config_path or os.path.join(STUDIO_DIR, "config.yaml")
        try:
            stamp = balance_lib.now_iso_cairo()
            balance_lib.save_veo_value("balance_units", set_balance,
                                       path)
            balance_lib.save_veo_value("updated_at", stamp, path)
        except (ValueError, OSError) as e:
            print("فشل حفظ الرصيد: %s" % e)
            return 1
        veo = dict(veo)
        veo["balance_units"] = set_balance
        veo["updated_at"] = stamp
        bal = set_balance
        print("حُفظ الرصيد الجديد (%d وحدة) في config.yaml مع وقت "
              "التحديث بتوقيت القاهرة (%s)."
              % (set_balance, stamp))
    try:
        result = balance_lib.forecast(bal, ren, cmin, cmax,
                                      updated_at=veo.get("updated_at"),
                                      cap_units=veo.get("cap_units"))
    except (ValueError, TypeError) as e:
        if str(e) == balance_lib.UNSET_BALANCE_MSG:
            # ن4: رصيد غير مضبوط — الرسالة وحدها بلا بادئة
            # «قيم غير صالحة:»؛ فهي ليست قيمة فاسدة بل غياب قراءة.
            print(balance_lib.UNSET_BALANCE_MSG)
        else:
            print("قيم غير صالحة: %s" % e)
        return 2
    print(balance_lib.format_forecast(result))
    return 0


def cmd_preview(cfg, video, caption=None, first_comment=None,
                out_dir=None, title=None):
    """صفحة معاينة HTML لفيديو قبل النشر (إطارات + صوت + فحص
    جودة + كابشن + أول تعليق). يرجع 0 عند النجاح."""
    from lib import preview as preview_lib
    try:
        out, result = preview_lib.build_preview(
            video, caption=caption, first_comment=first_comment,
            out_dir=expand(out_dir) if out_dir else None, title=title)
    except check_lib.CheckError as e:
        print("تعذرت المعاينة: %s" % e)
        return 1
    print("صفحة المعاينة: %s" % out)
    print(check_lib.format_report(result))
    return 0


# ---------------------------------------------------------------- jobs
def cmd_jobs_list(cfg, status=None, story=None, date=None, kind=None,
                  limit=20):
    """اعرض سجل المهام الدائم (runs/jobs.jsonl) — الأحدث أولًا."""
    runs_dir = expand(cfg["paths"]["runs_dir"])
    jobs = job_registry_lib.list_jobs(
        runs_dir, status=status, story=story, date=date, kind=kind,
        limit=limit)
    print(job_registry_lib.format_jobs(jobs))
    return 0


def cmd_jobs_show(cfg, job_id):
    """اعرض مهمة واحدة من سجل المهام بمعرّفها."""
    runs_dir = expand(cfg["paths"]["runs_dir"])
    job = job_registry_lib.get_job(runs_dir, job_id)
    if not job:
        print("لا توجد مهمة بهذا المعرف: %s" % job_id)
        return 1
    print(job_registry_lib.format_jobs([job]))
    return 0


# --------------------------------------------------------------- reframe
def cmd_reframe(cfg, video, out, focus_x=0.5, safety_margin=0):
    """أعد تأطير مقطع أفقي إلى عمودي 720×1280 (قصّ لا تمديد)."""
    try:
        result = avatar_aspect_lib.reframe_video(
            expand(video), expand(out), focus_x=focus_x,
            safety_margin=safety_margin)
    except avatar_aspect_lib.ReframeError as e:
        print("فشل إعادة التأطير: %s" % e)
        return 1
    print("أُعيد التأطير: %s" % result["output"])
    print("  المصدر: %sx%s → الخرج: %sx%s (قصّ x=%s w=%s)%s"
          % (result["source_width"], result["source_height"],
             result["out_width"], result["out_height"],
             result["crop"]["x"], result["crop"]["width"],
             " — بلا إعادة ترميز" if not result["reframed"] else ""))
    return 0


# ------------------------------------------------------------ shorts-cut
def cmd_shorts_cut(cfg, video, out_dir=None, count=3, phrases=None,
                   min_len=None, max_len=None):
    """قطّع فيديو طويل إلى شورتات عمودية 60–100 ثانية.

    --phrases ملف ASS اختياري (عبارات الفيديو الطويل) لتحسين
    اختيار النوافذ؛ والكابشنات المولّدة لكل شورت ملفات ASS
    منفصلة أسفل الشاشة فقط — حرقها داخل الفيديو خطوة لاحقة
    قبل النشر (فلتر subtitles).
    """
    video = expand(video)
    if not os.path.isfile(video):
        print("ملف الفيديو غير موجود: %s" % video)
        return 1
    if out_dir:
        out = expand(out_dir)
    else:
        out = os.path.join(
            expand(cfg["paths"]["videos_dir"]),
            "shorts-%s" % time.strftime("%Y%m%d-%H%M%S"))
    phrases_list = None
    if phrases:
        try:
            phrases_list = long_video.parse_ass(expand(phrases))
        except (OSError, long_video.LongVideoError) as e:
            print("تعذرت قراءة ملف العبارات: %s" % e)
            return 1
    kwargs = {}
    if min_len is not None:
        kwargs["min_len"] = min_len
    if max_len is not None:
        kwargs["max_len"] = max_len
    results = shorts_cut_lib.cut_shorts(
        video, out, count=count, phrases=phrases_list, **kwargs)
    print(shorts_cut_lib.format_report(results, video))
    return 0 if results else 1


# ------------------------------------------- queue publish (جولة v0.1.39)
def _queue_entries_with_publish(cfg, queue_file=None):
    """اقرأ عناصر الانتظار مع حالات نشرها (لأوامر queue)."""
    queue_path = _queue_path(cfg, queue_file)
    with open(queue_path, encoding="utf-8") as f:
        text = f.read()
    return queue_lib.entries_with_publish(text, queue_path)


def cmd_queue_publish_status(cfg, number, platform, status,
                             queue_file=None):
    """حدّث حالة نشر قصة في الطابور لمنصة واحدة."""
    if platform not in queue_lib.PUBLISH_PLATFORMS:
        print("منصة غير معروفة: %s (المسموح: %s)"
              % (platform, ", ".join(queue_lib.PUBLISH_PLATFORMS)))
        return 2
    if status not in queue_lib.PUBLISH_STATUSES:
        print("حالة غير معروفة: %s (المسموح: %s)"
              % (status, ", ".join(queue_lib.PUBLISH_STATUSES)))
        return 2
    queue_path = _queue_path(cfg, queue_file)
    if not os.path.isfile(queue_path):
        print("ملف الطابور غير موجود: %s" % queue_path)
        return 1
    try:
        queue_lib.set_platform_status(queue_path, number, platform,
                                      status)
    except queue_lib.QueueError as e:
        print("تعذر تحديث حالة النشر: %s" % e)
        return 1
    print("حُدثت حالة النشر: القصة %d — %s: %s"
          % (number, platform, status))
    return 0


def cmd_queue_publish_summary(cfg, queue_file=None):
    """ملخص حالات النشر لكل منصة في الطابور."""
    try:
        entries = _queue_entries_with_publish(cfg, queue_file)
    except OSError as e:
        print("تعذر قراءة ملف الطابور: %s" % e)
        return 1
    summary = queue_lib.publish_summary(entries)
    print("حالات النشر (%d قصة في الانتظار):" % summary["entries"])
    for platform in queue_lib.PUBLISH_PLATFORMS:
        counts = summary[platform]
        print("  %s: معلق %d — منشور %d — فاشل %d — متخطى %d"
              % (platform, counts["pending"], counts["published"],
                 counts["failed"], counts["skipped"]))
    return 0


def cmd_queue_pending(cfg, platform=None, queue_file=None):
    """اعرض القصص المعلقة النشر — بلا منصة: كل المنصات."""
    if platform is None:
        rc = 0
        for plat in queue_lib.PUBLISH_PLATFORMS:
            rc = max(rc, cmd_queue_pending(cfg, plat,
                                           queue_file=queue_file))
        return rc
    if platform not in queue_lib.PUBLISH_PLATFORMS:
        print("منصة غير معروفة: %s (المسموح: %s)"
              % (platform, ", ".join(queue_lib.PUBLISH_PLATFORMS)))
        return 2
    try:
        entries = _queue_entries_with_publish(cfg, queue_file)
    except OSError as e:
        print("تعذر قراءة ملف الطابور: %s" % e)
        return 1
    pending = queue_lib.pending_for_platform(entries, platform)
    if not pending:
        print("لا قصص معلقة على %s" % platform)
        return 0
    print("قصص معلقة على %s (%d):" % (platform, len(pending)))
    for entry in pending:
        print("  %d. %s" % (entry["number"], entry["title"]))
    return 0


def cmd_logs(cfg, today=True, limit=20):
    """آخر التشغيلات من runs/ ونتائجها بالعربي (اليوم افتراضيًا)."""
    from lib import runlog as runlog_lib
    runs_dir = expand(cfg["paths"]["runs_dir"])
    entries = runlog_lib.collect_runs(runs_dir, today_only=today,
                                      limit=limit)
    print(runlog_lib.format_runs(entries))
    return 0


def cmd_expand_motion_prompts(cfg, prompts_path, out_path,
                              expand_fn=None):
    """وسّع موجّهات حركة قصيرة من ملف JSON إلى موجّهات مفصلة.

    المدخلات: قائمة [{"id"?, "prompt"}]؛ والناتج قائمة
    [{"id", "prompt", "expanded_prompt", "expanded", "reason"}]
    تُكتب JSON في out_path مع ملخص عربي (كم وُسّع/كم رُجع
    للأصل + الأسباب). fail-open على مستوى العنصر: أي موجّه
    فشل توسيعه يُحفظ بأصله في الناتج ولا يُحذف أبدًا.
    expand_fn حقن اختباري؛ وبلاه تُستورد
    lib.prompt_expand.expand_motion_prompts (عقد جولة
    v0.1.54 — W1). خروج 2 على مدخلات فاسدة (ملف مفقود /
    JSON فاسد / عنصر بلا prompt)؛ و1 على فشل كتابة الناتج.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تحويل نصي صريح بلا إنتاج.
    in_path = expand(prompts_path)
    try:
        with open(in_path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        print("ملف الموجّهات غير موجود: %s" % in_path)
        return 2
    except (ValueError, OSError) as e:
        print("تعذّرت قراءة ملف الموجّهات %s: %s" % (in_path, e))
        return 2
    if not isinstance(raw, list):
        print("ملف الموجّهات يجب أن يكون قائمة JSON من العناصر "
              "(وصل نوع غير قائمة): %s" % in_path)
        return 2
    for index, item in enumerate(raw):
        if not isinstance(item, dict):
            print("عنصر الموجّه رقم %d ليس كائن JSON — كل عنصر "
                  "يجب أن يكون {\"id\"?, \"prompt\"}" % (index + 1))
            return 2
        prompt = item.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            print("عنصر الموجّه رقم %d بلا prompt صالح "
                  "(id=%s) — كل عنصر يحتاج prompt نصًا غير فارغ"
                  % (index + 1, item.get("id")))
            return 2
    if expand_fn is None:
        try:
            from lib import prompt_expand
            expand_fn = prompt_expand.expand_motion_prompts
        except ImportError:
            print("تحذير: وحدة التوسيع lib.prompt_expand غير متاحة — "
                  "رُجعت كل الموجّهات لأصلها")
            expand_fn = None
    results = None
    if expand_fn is not None:
        try:
            results = expand_fn(raw)
        except Exception:
            print("تحذير: فشل التوسيع كاملًا — رُجعت كل الموجّهات "
                  "لأصلها")
            results = None
    if not isinstance(results, list):
        results = []
    out_items = []
    for index, item in enumerate(raw):
        prompt = item["prompt"]
        result = results[index] if index < len(results) else None
        expanded_prompt = None
        expanded = False
        reason = None
        if isinstance(result, dict):
            reason = result.get("reason")
            if result.get("expanded") is True:
                candidate = result.get("expanded_prompt")
                if isinstance(candidate, str) and candidate.strip():
                    expanded_prompt = candidate
                    expanded = True
                else:
                    reason = reason or "expanded-prompt-missing"
            elif result.get("expanded") is False:
                reason = reason or "not-expanded"
        if not expanded:
            expanded_prompt = prompt
            reason = reason or "expansion-failed"
        out_items.append({
            "id": item.get("id"),
            "prompt": prompt,
            "expanded_prompt": expanded_prompt,
            "expanded": expanded,
            "reason": reason,
        })
    out_file = expand(out_path)
    parent = os.path.dirname(os.path.abspath(out_file))
    try:
        os.makedirs(parent, exist_ok=True)
        with open(out_file, "w", encoding="utf-8") as f:
            json.dump(out_items, f, ensure_ascii=False, indent=2, allow_nan=False)
    except OSError as e:
        print("تعذّرت كتابة الناتج في %s: %s" % (out_file, e))
        return 1
    total = len(out_items)
    done = sum(1 for row in out_items if row["expanded"])
    fell = total - done
    print("وُسّع %d من %d موجّهات؛ ورُجع %d للأصل."
          % (done, total, fell))
    if fell:
        reasons = {}
        for row in out_items:
            if not row["expanded"]:
                reasons[row["reason"]] = reasons.get(row["reason"], 0) + 1
        for reason, count in sorted(reasons.items()):
            print("الأسباب: %s (%d)" % (reason, count))
        for row in out_items:
            if not row["expanded"]:
                print("رُجع للأصل: %s — %s"
                      % (row["id"] if row["id"] is not None else "?",
                         row["reason"]))
    print("كُتب الناتج في: %s" % out_file)
    return 0


def _read_growth_text_file(path, what):
    """اقرأ ملفًا نصيًا لأوامر النمو؛ None مع رسالة عربية عند الفشل."""
    try:
        with open(expand(path), encoding="utf-8") as f:
            return f.read()
    except OSError as e:
        print("تعذّرت قراءة %s %s: %s" % (what, expand(path), e))
        return None


def _print_json(payload):
    """اطبع حمولة JSON خالصة (سطر واحد) — بلا أي نص قبلها."""
    print(json.dumps(payload, ensure_ascii=False, allow_nan=False))


def cmd_seo_check(cfg, title, description, tags, story_file=None,
                  as_json=False):
    """افحص عنوانًا ووصفًا ووسومًا قبل النشر (فحص SEO فقط).

    خروج 1 إن كان التقرير ok=False (فحص قبل النشر)، و0 إن
    كان ok=True، و2 على مدخل فاسد (ملف قصة مفقود/عنوان
    فارغ/وسوم غير صالحة). --json يطبع JSON خالصًا بلا أي
    سطر نصي قبله (درس v0.1.56).
    """
    del cfg  # الإعداد غير مستخدم: الأمر فحص نصي صريح بلا إنتاج.
    story_text = None
    if story_file:
        story_text = _read_growth_text_file(story_file, "ملف القصة")
        if story_text is None:
            return 2
    try:
        report = seo_check_lib.check_seo(title, description, tags,
                                         story_text=story_text)
    except (ValueError, TypeError) as e:
        print("مدخل فحص SEO غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(seo_check_lib.to_json_dict(report))
    else:
        print(seo_check_lib.format_report(report))
    return 0 if report["ok"] else 1


def cmd_title_lint(cfg, title=None, thumb=None, titles_file=None,
                   as_json=False):
    """دقّق عنوانًا ومصغرة كوحدة واحدة (أو رتّب عناوين من ملف).

    استشاري (تقرير/ترتيب): خروج 0 عند النجاح مهما كانت
    المشكلات، و2 على مدخل فاسد فقط (لا عنوان ولا ملف، أو
    ملف مفقود/فارغ، أو عنوان فارغ).
    """
    del cfg  # الإعداد غير مستخدم: الأمر فحص نصي صريح بلا إنتاج.
    if titles_file is not None and title is not None:
        print("مرّر --title أو --titles-file (أحدهما فقط)")
        return 2
    if titles_file is not None:
        text = _read_growth_text_file(titles_file, "ملف العناوين")
        if text is None:
            return 2
        titles = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if not titles:
            print("ملف العناوين فارغ — اكتب عنوانًا في كل سطر")
            return 2
        try:
            reports = title_lint_lib.rank_titles(titles, thumb)
        except (ValueError, TypeError) as e:
            print("مدخل تدقيق العناوين غير صالح: %s" % e)
            return 2
        if as_json:
            _print_json(reports)
        else:
            for i, report in enumerate(reports):
                if i:
                    print()
                print("العنوان %d (الأفضل أولًا):" % (i + 1))
                print(title_lint_lib.format_report(report))
        return 0
    if title is None:
        print("مرّر --title أو --titles-file")
        return 2
    try:
        report = title_lint_lib.lint_title(title, thumb)
    except (ValueError, TypeError) as e:
        print("مدخل تدقيق العنوان غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(report)
    else:
        print(title_lint_lib.format_report(report))
    return 0


def cmd_hook_score(cfg, hook=None, hook_file=None, story_file=None,
                   as_json=False):
    """قيّم هوكًا (أو هوكات من ملف) ورتّبها — أفضل اثنين مميزان.

    استشاري: خروج 0 عند النجاح مهما كانت الدرجات، و2 على
    مدخل فاسد فقط (لا هوك ولا ملف، أو ملف مفقود/فارغ، أو
    هوك فارغ).
    """
    del cfg  # الإعداد غير مستخدم: الأمر تقييم نصي صريح بلا إنتاج.
    if hook is not None and hook_file is not None:
        print("مرّر --hook أو --hook-file (أحدهما فقط)")
        return 2
    if hook_file is not None:
        text = _read_growth_text_file(hook_file, "ملف الهوكات")
        if text is None:
            return 2
        hooks = [ln.strip() for ln in text.splitlines() if ln.strip()]
    elif hook is not None:
        hooks = [hook]
    else:
        print("مرّر --hook أو --hook-file — لا هوك ولا ملف")
        return 2
    if not hooks:
        print("لا هوكات — ملف الهوكات فارغ أو الهوك فارغ")
        return 2
    story_text = None
    if story_file:
        story_text = _read_growth_text_file(story_file, "ملف القصة")
        if story_text is None:
            return 2
    try:
        panels = hook_panel_lib.score_hooks(hooks,
                                            story_text=story_text)
    except Exception as e:
        print("مدخل تقييم الهوك غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(panels)
    else:
        print(hook_panel_lib.format_panel(panels))
    return 0


def cmd_viral_rank(cfg, videos_file, top=5, as_json=False):
    """رتّب فيديوهات بمضاعف كل قناة على وسيطها الخاص.

    استشاري: خروج 0 عند النجاح، و2 على ملف مفقود/JSON
    فاسد/قائمة غير صالحة.
    """
    del cfg  # الإعداد غير مستخدم: الأمر ترتيب نصي صريح بلا إنتاج.
    path = expand(videos_file)
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        print("ملف الفيديوهات غير موجود: %s" % path)
        return 2
    except (ValueError, OSError) as e:
        print("تعذّرت قراءة ملف الفيديوهات %s: %s" % (path, e))
        return 2
    try:
        result = viral_rank_lib.rank_outliers(raw, top_n=top)
    except (ValueError, TypeError) as e:
        print("مدخل ترتيب الشواذ غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(result)
    else:
        print(viral_rank_lib.format_report(result))
    return 0


def cmd_retention_read(cfg, csv_file, duration=None, transcript_file=None,
                       as_json=False):
    """اقرأ تصدير احتفاظ Studio (CSV) وشخّص أكبر تسرب.

    استشاري: خروج 0 عند النجاح، و2 على ملف مفقود/CSV فاسد/
    مدة غير صالحة.
    """
    del cfg  # الإعداد غير مستخدم: الأمر قراءة نصية صريحة بلا إنتاج.
    transcript_text = None
    if transcript_file:
        transcript_text = _read_growth_text_file(
            transcript_file, "ملف النص المكتوب")
        if transcript_text is None:
            return 2
    try:
        result = retention_read_lib.read_retention(
            expand(csv_file), duration=duration,
            transcript_text=transcript_text)
    except (ValueError, TypeError) as e:
        print("مدخل قراءة الاحتفاظ غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(result)
    else:
        print(retention_read_lib.format_report(result))
    return 0


def cmd_channel_audit(cfg, titles_file, hooks_file=None,
                      thumb_texts_file=None, dates_file=None,
                      retention_csv=None, duration=None, title=None,
                      description=None, tags=None, as_json=False):
    """دقّق القناة وينتهِ في إصلاح واحد (قائمة yt-audit).

    استشاري: خروج 0 عند النجاح مهما كان الإصلاح، و2 على مدخل
    فاسد فقط (ملف عناوين مفقود/فارغ، تواريخ غير صالحة، CSV
    فاسد، بيانات نشر ناقصة).
    """
    del cfg  # الإعداد غير مستخدم: الأمر تقرير صريح بلا إنتاج.
    text = _read_growth_text_file(titles_file, "ملف العناوين")
    if text is None:
        return 2
    titles = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not titles:
        print("ملف العناوين فارغ — اكتب عنوانًا في كل سطر")
        return 2
    hooks = None
    if hooks_file:
        htext = _read_growth_text_file(hooks_file, "ملف الهوكات")
        if htext is None:
            return 2
        hooks = [ln.strip() for ln in htext.splitlines() if ln.strip()]
    thumb_texts = None
    if thumb_texts_file:
        ttext = _read_growth_text_file(thumb_texts_file,
                                       "ملف نصوص المصغرات")
        if ttext is None:
            return 2
        # سطر لكل عنوان؛ سطر فارغ يعني بلا نص مصغرة لذلك العنوان.
        thumb_texts = [ln.strip() or None for ln in ttext.splitlines()]
    dates = None
    if dates_file:
        dtext = _read_growth_text_file(dates_file, "ملف تواريخ الرفع")
        if dtext is None:
            return 2
        dates = [ln.strip() for ln in dtext.splitlines() if ln.strip()]
    latest_meta = None
    if title is not None or description is not None or tags is not None:
        if title is None or description is None or tags is None:
            print("بيانات النشر الأخيرة تحتاج --title و--description "
                  "و--tags معًا")
            return 2
        latest_meta = {"title": title, "description": description,
                       "tags": tags}
    try:
        result = channel_audit_lib.audit_channel(
            titles, hooks=hooks, thumb_texts=thumb_texts,
            upload_dates=dates,
            retention_csv=expand(retention_csv) if retention_csv else None,
            retention_duration=duration, latest_meta=latest_meta)
    except (ValueError, TypeError) as e:
        print("مدخل تدقيق القناة غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(channel_audit_lib.to_json_dict(result))
    else:
        print(channel_audit_lib.format_report(result))
    return 0


# ------------------------------------------- trend-scout (جولة v0.1.58)
def cmd_trend_scout(cfg, videos_file, top_n=5, as_json=False):
    """كشّاف ترندات أسبوعي: رتّب فيديوهات عامة واقترح إدخالات طابور.

    استشاري: خروج 0 عند النجاح، و2 على مدخل فاسد (ملف مفقود
    أو JSON فاسد أو فيديو بلا قناة/عنوان). --json يطبع JSON
    خالصًا بلا أي سطر نصي قبله (درس v0.1.56 — و`to_json`
    هنا يرجع سلسلة جاهزة فتُطبع كما هي بلا ترميز مزدوج).
    الاقتراحات لا تكتب في الطابور أبدًا — المشغّل ينسخها
    بنفسه.
    """
    del cfg  # الإعداد غير مستخدم: الأمر بحث نصي صريح بلا إنتاج.
    text = _read_growth_text_file(videos_file, "ملف الفيديوهات")
    if text is None:
        return 2
    try:
        result = trend_scout_lib.scout_trends(text, top_n=top_n)
    except (ValueError, TypeError) as e:
        print("مدخل كشّاف الترند غير صالح: %s" % e)
        return 2
    if as_json:
        print(trend_scout_lib.to_json(result), end="")
    else:
        print(trend_scout_lib.format_report(result))
    return 0


# ------------------------------------------- scene-shorts (جولة v0.1.58)
def cmd_scene_shorts(cfg, video, scenes_file, out_dir=None, phrases=None,
                     full_hook="", as_json=False):
    """قصّ فيديو طويل إلى أجزاء مشهدية عمودية 60–100 ثانية.

    مشاهد كاملة فقط؛ والجزء غير المكتمل يُسجَّل في التقرير
    ولا يُحذف بصمت. خروج 0 إن قُصّ جزء مكتمل واحد على الأقل،
    و1 إن لم يُقصّ أي جزء مكتمل، و2 على مدخل فاسد (فيديو
    مفقود أو ملف مشاهد/عبارات فاسد). --json يطبع JSON خالصًا.
    """
    video = expand(video)
    scenes_text = _read_growth_text_file(scenes_file, "ملف المشاهد")
    if scenes_text is None:
        return 2
    try:
        scenes = json.loads(scenes_text)
    except ValueError as e:
        print("ملف المشاهد JSON فاسد: %s" % e)
        return 2
    phrases_list = None
    if phrases:
        try:
            phrases_list = long_video.parse_ass(expand(phrases))
        except (OSError, long_video.LongVideoError) as e:
            print("تعذّرت قراءة ملف العبارات: %s" % e)
            return 2
    if out_dir:
        out = expand(out_dir)
    else:
        out = os.path.join(
            expand(cfg["paths"]["videos_dir"]),
            "scene-shorts-%s" % time.strftime("%Y%m%d-%H%M%S"))
    try:
        info = check_lib.probe(video)
        results = scene_shorts_lib.cut_scene_shorts(
            video, scenes, out, phrases=phrases_list)
    except scene_shorts_lib.SceneShortsError as e:
        print("تعذّر تقطيع المشاهد: %s" % e)
        return 2
    except (check_lib.CheckError, OSError, ValueError, KeyError,
            TypeError) as e:
        print("مدخل تقطيع المشاهد غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json({"source": video, "duration": info["duration"],
                     "parts": results})
    else:
        print(scene_shorts_lib.format_comparison_report(
            results, video, info["duration"], full_hook=full_hook))
    return 0 if any(r.get("output") for r in results) else 1


# ------------------------------------------- tiktok-check (جولة v0.1.58)
def cmd_tiktok_check(cfg, title, caption, hook=None, moral="",
                     story_file=None, queue_file=None, needed=7,
                     trend_keywords=None, as_json=False):
    """افحص شورتًا قبل نشره على TikTok (فحص فقط).

    تغليف رقيق فوق `lib.tiktok_check.cmd_tiktok_check` بنفس
    رموز الخروج: 1 إن كان التقرير غير سليم (فحص قبل النشر)،
    و0 إن كان سليمًا، و2 على مدخل فاسد. --json خالص.
    """
    keywords = None
    if trend_keywords:
        if isinstance(trend_keywords, str):
            keywords = [k.strip() for k in trend_keywords.split(",")
                        if k.strip()]
        else:
            keywords = list(trend_keywords)
    return tiktok_check_lib.cmd_tiktok_check(
        cfg, title, caption, hook=hook, moral=moral,
        story_file=story_file, queue_file=queue_file, needed=needed,
        trend_keywords=keywords, as_json=as_json)


# ------------------------------------------- script-check (جولة v0.1.58)
def cmd_script_check(cfg, script_file, as_json=False, timed_phrases=None,
                     narration_audio=None, narration_wpm=None,
                     narration_duration=None):
    """بوابة سكريبت نصية قبل الإنتاج (مرحلة السكريبت).

    تغليف فوق `lib.script_check.cmd_script_check`: خروج 0
    سليم، و1 تقرير غير سليم، و2 مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر فحص نصي صريح بلا إنتاج.
    args = argparse.Namespace(
        script=script_file, json=as_json, timed_phrases=timed_phrases,
        narration_audio=narration_audio, narration_wpm=narration_wpm,
        narration_duration=narration_duration)
    return script_check_lib.cmd_script_check(args)


# ------------------------------------------- topic-brief (جولة v0.1.58)
def cmd_topic_brief(cfg, theme=None, input_file=None, candidates_file=None,
                    queue_file=None, as_json=False):
    """موجز بحث لموضوع قبل الكتابة (مرحلة البحث).

    إما ملف JSON واحد (--input) بصيغة {theme, candidates,
    existing_titles}، أو --theme مع --candidates-file (قائمة
    JSON بصيغة مرشحي trend-scout) و--queue-file (نص الطابور —
    قراءة فقط لعناوينه الحالية). خروج 0 عند النجاح، و2 على
    مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر بحث نصي صريح بلا إنتاج.
    candidates = []
    existing = []
    if input_file is not None:
        text = _read_growth_text_file(input_file, "ملف مدخل الموجز")
        if text is None:
            return 2
        try:
            payload = json.loads(text)
        except ValueError as e:
            print("ملف مدخل الموجز JSON فاسد: %s" % e)
            return 2
        if not isinstance(payload, dict):
            print("ملف مدخل الموجز يجب أن يحوي قاموسًا واحدًا")
            return 2
        theme = payload.get("theme")
        candidates = payload.get("candidates", [])
        existing = payload.get("existing_titles", [])
    else:
        if candidates_file:
            ctext = _read_growth_text_file(candidates_file,
                                           "ملف المرشحين")
            if ctext is None:
                return 2
            try:
                candidates = json.loads(ctext)
            except ValueError as e:
                print("ملف المرشحين JSON فاسد: %s" % e)
                return 2
        if queue_file:
            qtext = _read_growth_text_file(queue_file, "ملف الطابور")
            if qtext is None:
                return 2
            try:
                existing = topic_brief_lib.titles_from_queue_text(qtext)
            except topic_brief_lib.BriefError as e:
                print("تعذّرت قراءة عناوين الطابور: %s" % e)
                return 2
    try:
        brief = topic_brief_lib.build_brief(theme, candidates, existing)
    except (topic_brief_lib.BriefError, ValueError, TypeError) as e:
        print("مدخل موجز البحث غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(brief)
    else:
        print(brief["brief_text"])
    return 0


# ------------------------------------------- hook-title (جولة v0.1.58)
def cmd_hook_title(cfg, video, title, out=None, as_json=False, force=False):
    """عنوان هوك كبير مكتوب أول 3 ثوانٍ — على شورت جاهز.

    --json يعرض مواصفة العنوان فقط (بلا حرق) بأبعاد الفيديو
    إن زُوّد، وإلا 720×1280. بلا --json يحرق العنوان في
    الفيديو (إعادة ترميز على نمط shorts_cut). خروج 0 عند
    النجاح، و1 عند فشل الحرق، و2 على مدخل فاسد (فيديو مفقود
    أو عنوان فارغ). العنوان في النطاق الأوسط فقط — أبدًا في
    الثلث العلوي أو منطقة الكابشنات (قرار 10:09 — التغيير
    الوحيد في ثوابت الصيغة بهذه الجولة).
    """
    del cfg  # الإعداد غير مستخدم: الأمر خطوة مستقلة على فيديو جاهز.
    if not title or not title.strip():
        print("نص الهوك فارغ — عنوان الهوك من نص السكريبت نفسه، "
              "بلا اختراع نص")
        return 2
    if as_json:
        width, height = 720, 1280
        if video:
            video = expand(video)
            if not os.path.isfile(video):
                print("ملف الفيديو غير موجود: %s" % video)
                return 2
            try:
                info = check_lib.probe(video)
                width, height = info["width"], info["height"]
            except check_lib.CheckError as e:
                print("تعذّر فحص الفيديو: %s" % e)
                return 2
        try:
            spec = hook_title_lib.hook_title_spec(title, width, height)
        except hook_title_lib.HookTitleError as e:
            print("مواصفة عنوان الهوك غير صالحة: %s" % e)
            return 2
        _print_json(spec)
        return 0
    if not video:
        print("مرّر --video (فيديو الشورت الجاهز)")
        return 2
    video = expand(video)
    if not os.path.isfile(video):
        print("ملف الفيديو غير موجود: %s" % video)
        return 2
    if out:
        out_path = expand(out)
    else:
        base, ext = os.path.splitext(os.path.abspath(video))
        out_path = base + "-hook-title" + (ext or ".mp4")
    try:
        hook_title_lib.apply_hook_title(video, title, out_path,
                                        force=force)
    except hook_title_lib.HookTitleError as e:
        print("تعذّر حرق عنوان الهوك: %s" % e)
        return 1
    print("حُرق عنوان الهوك «%s» في أول 3 ثوانٍ: %s"
          % (title.strip(), out_path))
    return 0


# ------------------------------------------- subscribe-cta
# (جولة يوتيوب للربح 2026-11-30 — §7: تحويل المشاهدات
# لمشتركين 0.34% فقط)
def cmd_subscribe_cta(cfg, video, text=None, out=None, as_json=False,
                      force=False):
    """دعوة اشتراك مكتوبة في آخر 3 ثوانٍ — على شورت جاهز.

    على نمط cmd_hook_title تمامًا: --json يعرض مواصفة الدعوة
    فقط (بلا حرق) بأبعاد ومدة الفيديو — فيحتاج --video لمعرفة
    المدة؛ وبلا --json يحرق الدعوة في الفيديو (إعادة ترميز
    على نمط shorts_cut). خروج 0 عند النجاح، و1 عند فشل
    الحرق، و2 على مدخل فاسد (فيديو مفقود أو فيديو أقصر من
    3 ثوانٍ أو بلا فيديو في وضع --json). الدعوة في النطاق
    الأوسط فقط — أبدًا في الثلث العلوي أو منطقة الكابشنات؛
    والنص الافتراضي نص الاشتراك القياسي
    (lib.hook_title.SUBSCRIBE_CTA_TEXT).
    """
    del cfg  # الإعداد غير مستخدم: الأمر خطوة مستقلة على فيديو جاهز.
    text = (text or "").strip() \
        or hook_title_lib.SUBSCRIBE_CTA_TEXT
    if as_json:
        if not video:
            print("وضع --json يحتاج --video لمعرفة مدة الفيديو "
                  "(الدعوة في آخر 3 ثوانٍ)")
            return 2
        video = expand(video)
        if not os.path.isfile(video):
            print("ملف الفيديو غير موجود: %s" % video)
            return 2
        try:
            info = check_lib.probe(video)
        except check_lib.CheckError as e:
            print("تعذّر فحص الفيديو: %s" % e)
            return 2
        try:
            spec = hook_title_lib.subscribe_cta_spec(
                text, info["duration"], info["width"], info["height"])
        except hook_title_lib.HookTitleError as e:
            print("مواصفة دعوة الاشتراك غير صالحة: %s" % e)
            return 2
        _print_json(spec)
        return 0
    if not video:
        print("مرّر --video (فيديو الشورت الجاهز)")
        return 2
    video = expand(video)
    if not os.path.isfile(video):
        print("ملف الفيديو غير موجود: %s" % video)
        return 2
    if out:
        out_path = expand(out)
    else:
        base, ext = os.path.splitext(os.path.abspath(video))
        out_path = base + "-subscribe-cta" + (ext or ".mp4")
    try:
        hook_title_lib.apply_subscribe_cta(video, out_path, text,
                                           force=force)
    except hook_title_lib.HookTitleError as e:
        print("تعذّر حرق دعوة الاشتراك: %s" % e)
        return 1
    print("حُرقت دعوة الاشتراك «%s» في آخر 3 ثوانٍ: %s"
          % (text, out_path))
    return 0


# ------------------------------------------- SRE (جولة v0.1.60)
def _load_json_file(path, what):
    """اقرأ ملف JSON وأعد محتواه؛ None مع رسالة عربية عند الفشل."""
    text = _read_growth_text_file(path, what)
    if text is None:
        return None
    try:
        return json.loads(text)
    except ValueError as e:
        print("%s JSON فاسد: %s" % (what, e))
        return None


def _write_mapping_json(mapping, path, what):
    """اكتب mapping في ملف JSON؛ True عند النجاح."""
    try:
        with open(expand(path), "w", encoding="utf-8") as f:
            json.dump(mapping, f, ensure_ascii=False, indent=2, allow_nan=False)
            f.write("\n")
    except OSError as e:
        print("تعذّرت كتابة %s %s: %s" % (what, expand(path), e))
        return False
    return True


def cmd_reliability_report(cfg, runs_file, window_days=30, as_json=False):
    """تقرير موثوقية من سجلات تشغيل (قراءة/تشخيص فقط).

    تغليف رقيق فوق `lib.reliability_report.build_reliability_report`:
    خروج 0 عند النجاح، و2 على مدخل فاسد (ملف غائب أو JSON تالف
    أو ليس قائمة أو نافذة غير صالحة). --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تقرير من ملف صريح.
    if not isinstance(window_days, int) or isinstance(window_days, bool) \
            or window_days <= 0:
        print("نافذة التقرير --window-days يجب أن تكون عددًا صحيحًا موجبًا")
        return 2
    runs = _load_json_file(runs_file, "ملف سجلات التشغيل")
    if runs is None:
        return 2
    if not isinstance(runs, list):
        print("ملف سجلات التشغيل يجب أن يحوي قائمة سجلات")
        return 2
    try:
        report = reliability_report_lib.build_reliability_report(
            runs, window_days=window_days)
    except (ValueError, TypeError) as e:
        print("مدخل تقرير الموثوقية غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(report)
        return 0
    print("تقرير الموثوقية (%s يومًا): %d تشغيلًا، %d فاشلًا "
          "(معدل فشل %.1f%%)"
          % (window_days, report["total_runs"], report["failed"],
             report["failure_rate"] * 100))
    for kind, stats in sorted(report["by_kind"].items()):
        if stats["total"]:
            print("  %s: %d تشغيلًا، معدل فشل %.1f%%"
                  % (kind, stats["total"],
                     stats["failure_rate"] * 100))
    return 0


def cmd_failure_classify(cfg, text=None, file=None, as_json=False):
    """صنّف نص فشل إلى بيئة/كود/خارجي/غير معروف (قراءة فقط).

    تغليف رقيق فوق `lib.failure_classify.classify_failure`:
    واحد من --text أو --file إلزامي (وإلا خروج 2)، وخروج 0
    عند النجاح، و2 على مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تصنيف نص صريح.
    if bool(text) == bool(file):
        print("مرّر --text أو --file (أحدهما فقط)")
        return 2
    if file is not None:
        text = _read_growth_text_file(file, "ملف نص الفشل")
        if text is None:
            return 2
    result = failure_classify_lib.classify_failure(text)
    if as_json:
        _print_json(result)
        return 0
    print("تصنيف الفشل: %s (ثقة %s)"
          % (result["class"], result["confidence"]))
    if result["signals"]:
        print("  الإشارات: %s" % ", ".join(result["signals"]))
    print("  الخطوة التالية: %s" % result["suggestion"])
    return 0


def cmd_incident_probe(cfg, context_file, mask=False, mapping_out=None,
                       as_json=False):
    """حقّق في حادثة من سياق JSON جاهز (قراءة فقط).

    تغليف رقيق فوق `lib.incident_probe.probe_incident`: خروج 0
    عند النجاح، و2 على مدخل فاسد (ملف غائب أو JSON تالف أو ليس
    قاموسًا). مع --mask تُخفى الاقتباسات ونص الفشل في المخرجات
    عبر `lib.id_mask`، والـmapping يُكتب في --mapping-out فقط
    إن طُلب — ولا يُطبع أبدًا في stdout. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تحقيق من ملف صريح.
    context = _load_json_file(context_file, "ملف سياق الحادثة")
    if context is None:
        return 2
    if not isinstance(context, dict):
        print("ملف سياق الحادثة يجب أن يحوي قاموسًا واحدًا")
        return 2
    try:
        report = incident_probe_lib.probe_incident(context)
    except (ValueError, TypeError) as e:
        print("مدخل تحقيق الحادثة غير صالح: %s" % e)
        return 2
    if mask:
        report, mapping = id_mask_lib.mask_record(report)
        if mapping_out is not None:
            if not _write_mapping_json(mapping, mapping_out,
                                       "ملف الـmapping"):
                return 2
    if as_json:
        _print_json(report)
        return 0
    cause = report["likely_root_cause"]
    print("تحقيق الحادثة: %s" % report["title"])
    print("  السبب الجذري المحتمل: %s — %s (ثقة %s)"
          % (cause["class"], cause["summary"], cause["confidence"]))
    for hyp in report["hypotheses"]:
        print("  فرضية %s: %s"
              % (hyp["hypothesis"], hyp["status"]))
    for step in report["next_steps"]:
        print("  - %s" % step)
    return 0


def cmd_id_mask(cfg, text=None, file=None, mapping_out=None,
                redact=False, unmask=False, mapping_file=None,
                as_json=False):
    """أخفِ معرّفات في نص أو أعد إظهارها (قراءة فقط على المدخل).

    افتراضيًا يطبع {"masked": ...}؛ ومع --redact يطبع
    {"redacted": ...} بلا mapping (حجب نهائي للأسرار)؛ ومع
    --unmask --mapping P يطبع {"unmasked": ...}. الـmapping
    يُكتب في --mapping-out فقط إن طُلب — ولا يُطبع أبدًا في
    stdout. خروج 0 عند النجاح، و2 على مدخل فاسد (لا نص ولا
    ملف، أو كلاهما، أو mapping غائب/فاسد، أو --unmask بلا
    --mapping). --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تحويل نص صريح.
    if unmask:
        if mapping_file is None:
            print("--unmask يحتاج --mapping (ملف الـmapping)")
            return 2
        mapping = _load_json_file(mapping_file, "ملف الـmapping")
        if mapping is None:
            return 2
        if not isinstance(mapping, dict):
            print("ملف الـmapping يجب أن يحوي قاموسًا واحدًا")
            return 2
    if bool(text) == bool(file):
        print("مرّر --text أو --file (أحدهما فقط)")
        return 2
    if file is not None:
        text = _read_growth_text_file(file, "ملف النص")
        if text is None:
            return 2
    if unmask:
        result = id_mask_lib.unmask_text(text, mapping)
        if as_json:
            _print_json({"unmasked": result})
        else:
            print(result)
        return 0
    if redact:
        result = id_mask_lib.redact_secrets(text)
        if as_json:
            _print_json({"redacted": result})
        else:
            print(result)
        return 0
    masked, mapping = id_mask_lib.mask_text(text)
    if mapping_out is not None:
        if not _write_mapping_json(mapping, mapping_out, "ملف الـmapping"):
            return 2
    if as_json:
        _print_json({"masked": masked})
    else:
        print(masked)
    return 0


def cmd_runbook_check(cfg, runbook=None, runbook_file=None, root=".",
                      as_json=False):
    """افحص دفتر تشغيل (قراءة فقط — بلا أي إصلاح).

    تغليف رقيق فوق `lib.runbook_check`: --runbook اسم دفتر
    مدمج (env-restore أو publish-failure) أو --runbook-file
    مسار ملف (أحدهما فقط). خروج 0 إن نجح الكل أو تُخطي فقط،
    و1 إن فشلت أي خطوة، و2 على مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر فحص دفتر صريح.
    if bool(runbook) == bool(runbook_file):
        print("مرّر --runbook أو --runbook-file (أحدهما فقط)")
        return 2
    if runbook is not None:
        if not runbook.replace("-", "").replace("_", "").isalnum():
            print("اسم الدفتر غير صالح: %s" % runbook)
            return 2
        studio_dir = os.path.dirname(os.path.abspath(__file__))
        runbooks_dir = os.path.join(studio_dir, "lib", "runbooks")
        # ملفات الدفاتر المدمجة بشرطة سفلية (env_restore.json)
        # بينما معرّفاتها بشرطة عادية (env-restore) — جرّب الاسمين.
        runbook_file = None
        for candidate in (runbook + ".json",
                          runbook.replace("-", "_") + ".json"):
            path = os.path.join(runbooks_dir, candidate)
            if os.path.isfile(path):
                runbook_file = path
                break
        if runbook_file is None:
            print("الدفتر المدمج غير موجود: %s" % runbook)
            return 2
    try:
        data = runbook_check_lib.load_runbook(expand(runbook_file))
    except runbook_check_lib.RunbookError as e:
        print("تعذّر تحميل الدفتر: %s" % e)
        return 2
    try:
        result = runbook_check_lib.check_runbook(data, root=root or ".")
    except runbook_check_lib.RunbookError as e:
        print("الدفتر غير صالح: %s" % e)
        return 2
    if as_json:
        _print_json(result)
    else:
        summary = result["summary"]
        print("فحص الدفتر «%s»: %d ناجحة، %d فاشلة، %d متخطاة"
              % (result["title"], summary["passed"], summary["failed"],
                 summary["skipped"]))
        for step in result["steps"]:
            print("  [%s] %s — %s"
                  % (step["status"], step["title"], step["detail"]))
    return 0 if result["summary"]["ok"] else 1


def cmd_failure_drill(cfg, drill=None, all_drills=False, workdir=None,
                      keep=False, as_json=False):
    """درّب على عطل اصطناعي وتحقّق من أن الكشف يعمل (قراءة فقط
    خارج مجلد عمل مؤقت — لا يمسّ أي ملف حقيقي).

    تغليف رقيق فوق `lib.failure_drill`: افتراضيًا --all، أو
    --drill ID لعطل واحد. خروج 0 إن نجح الكل في الكشف، و1 إن
    فشل أي drill في الكشف، و2 على drill مجهول أو مدخل فاسد.
    --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تدريب اصطناعي صريح.
    if drill is not None and all_drills:
        print("مرّر --drill أو --all (أحدهما فقط)")
        return 2
    if workdir is not None:
        workdir = expand(workdir)
        try:
            os.makedirs(workdir, exist_ok=True)
        except OSError as e:
            print("تعذّر إنشاء مجلد العمل: %s" % e)
            return 2
    try:
        if drill is not None:
            result = failure_drill_lib.run_drill(drill, workdir=workdir,
                                                 keep=keep)
            ok = result["status"] == "pass"
        else:
            result = failure_drill_lib.run_all_drills(workdir=workdir,
                                                      keep=keep)
            ok = result["summary"]["ok"]
    except failure_drill_lib.DrillError as e:
        print("تعذّر التدريب: %s" % e)
        return 2
    if as_json:
        _print_json(result)
    else:
        if drill is not None:
            print("تدريب «%s»: %s — %s"
                  % (result["title"], result["status"],
                     result["detail"]))
        else:
            summary = result["summary"]
            print("تدريبات الأعطال: %d ناجحة من %d"
                  % (summary["passed"], summary["total"]))
            for item in result["drills"]:
                print("  [%s] %s — %s"
                      % (item["status"], item["title"], item["detail"]))
    return 0 if ok else 1


# ------------------------------------------- keyword-analyze (جولة v0.1.61)
def cmd_keyword_analyze(cfg, keyword=None, metrics_json=None,
                        keywords_json=None, as_json=False):
    """حلّل كلمة مفتاحية (أو دفعية) وقدّر صعوبة استهدافها.

    تغليف رقيق فوق `lib.keyword_analyze`: كلمة واحدة
    (--keyword مع --metrics-json اختياري)، أو دفعية
    (--keywords-json). خروج 0 عند النجاح، و2 على مدخل فاسد
    (ملف مفقود/JSON فاسد/كلمة فارغة). --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تحليل بيانات صريحة.
    if keywords_json is not None:
        if keyword is not None or metrics_json is not None:
            print("مرّر --keywords-json أو --keyword (أحدهما فقط)")
            return 2
        text = _read_growth_text_file(keywords_json, "ملف الكلمات")
        if text is None:
            return 2
        try:
            result = keyword_analyze_lib.analyze_keywords(text)
        except (ValueError, TypeError) as e:
            print("مدخل محلّل الكلمات غير صالح: %s" % e)
            return 2
    else:
        if not keyword:
            print("مرّر --keyword أو --keywords-json")
            return 2
        metrics = None
        if metrics_json is not None:
            payload = _load_json_file(metrics_json, "ملف مقاييس الكلمة")
            if payload is None:
                return 2
            if not isinstance(payload, dict):
                print("ملف مقاييس الكلمة يجب أن يحوي قاموسًا واحدًا")
                return 2
            inner = payload.get("metrics")
            metrics = inner if isinstance(inner, dict) else payload
        try:
            result = keyword_analyze_lib.analyze_keyword(keyword, metrics)
        except (ValueError, TypeError) as e:
            print("مدخل محلّل الكلمات غير صالح: %s" % e)
            return 2
    if as_json:
        print(keyword_analyze_lib.to_json(result), end="")
    else:
        print(keyword_analyze_lib.format_report(result))
    return 0


# ------------------------------------------- content-optimize (جولة v0.1.61)
def cmd_content_optimize(cfg, title, keyword, body_file, description="",
                         phrases_json=None, as_json=False):
    """قيّم محتوى ضد كلمة مفتاحية (درجة 0–100، النطاق الصحي 55–75).

    تغليف رقيق فوق `lib.content_optimizer`: العنوان والكلمة
    ونص ملف (--body-file) ووصف اختياري وعبارات موصى بها
    اختيارية (--phrases-json). خروج 0 عند النجاح، و2 على مدخل
    فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تقييم نص صريح.
    body = _read_growth_text_file(body_file, "ملف نص المحتوى")
    if body is None:
        return 2
    phrases = None
    if phrases_json is not None:
        phrases = _load_json_file(phrases_json, "ملف العبارات الموصى بها")
        if phrases is None:
            return 2
        if not isinstance(phrases, list):
            print("ملف العبارات الموصى بها يجب أن يحوي قائمة")
            return 2
    try:
        result = content_optimizer_lib.optimize_content(
            title, description, body, keyword,
            recommended_phrases=phrases)
    except (ValueError, TypeError) as e:
        print("مدخل محسِّن المحتوى غير صالح: %s" % e)
        return 2
    if as_json:
        print(content_optimizer_lib.to_json(result), end="")
    else:
        print(content_optimizer_lib.format_report(result))
    return 0


# ------------------------------------------- keyword-generate (جولة v0.1.61)
def cmd_keyword_generate(cfg, seed, corpus_json=None, limit=20,
                         as_json=False):
    """ولّد كلمات مفتاحية ذات صلة من بذرة (بلا أحجام مخترعة).

    تغليف رقيق فوق `lib.keyword_generate`: البذرة إلزامية،
    وcorpus اختياري (--corpus-json)، و--limit (1–100،
    الافتراضي 20). خروج 0 عند النجاح، و2 على مدخل فاسد.
    --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر توليد من بذرة صريحة.
    corpus = None
    if corpus_json is not None:
        text = _read_growth_text_file(corpus_json, "ملف corpus الكلمات")
        if text is None:
            return 2
        corpus = text
    try:
        result = keyword_generate_lib.generate_keywords(
            seed, corpus=corpus, limit=limit)
    except (ValueError, TypeError) as e:
        print("مدخل مولّد الكلمات غير صالح: %s" % e)
        return 2
    if as_json:
        print(keyword_generate_lib.to_json(result), end="")
    else:
        print(keyword_generate_lib.format_report(result))
    return 0


# ------------------------------------------- micro-niche (جولة v0.1.61)
def cmd_micro_niche(cfg, niches_json, library_json=None, as_json=False):
    """ابحث عن تخصصات دقيقة قليلة المنافسة (فرصة/مزدحم/بلا طلب).

    تغليف رقيق فوق `lib.micro_niche`: ملف تخصصات
    (--niches-json) ومكتبة قصصنا اختيارية (--library-json
    أو مضمّنة في الملف نفسه). خروج 0 عند النجاح، و2 على
    مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر بحث في بيانات صريحة.
    text = _read_growth_text_file(niches_json, "ملف التخصصات")
    if text is None:
        return 2
    library = None
    if library_json is not None:
        library = _load_json_file(library_json, "ملف مكتبة القصص")
        if library is None:
            return 2
        if not isinstance(library, list):
            print("ملف مكتبة القصص يجب أن يحوي قائمة")
            return 2
    try:
        result = micro_niche_lib.find_micro_niches(text, library=library)
    except (ValueError, TypeError) as e:
        print("مدخل باحث التخصصات غير صالح: %s" % e)
        return 2
    if as_json:
        print(micro_niche_lib.to_json(result), end="")
    else:
        print(micro_niche_lib.format_report(result))
    return 0


# ------------------------------------------- page-analyze (جولة v0.1.61)
def cmd_page_analyze(cfg, page_json, as_json=False):
    """حلّل صفحة/فيديو (عنوان + وصف + وسوم) واقترح تحسينات.

    تغليف رقيق فوق `lib.page_analyze`: ملف صفحة واحد
    (--page-json). خروج 0 عند النجاح، و2 على مدخل فاسد.
    --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر تحليل صفحة صريحة.
    text = _read_growth_text_file(page_json, "ملف الصفحة")
    if text is None:
        return 2
    try:
        result = page_analyze_lib.analyze_page(text)
    except (ValueError, TypeError) as e:
        print("مدخل محلّل الصفحة غير صالح: %s" % e)
        return 2
    if as_json:
        print(page_analyze_lib.to_json(result), end="")
    else:
        print(page_analyze_lib.format_report(result))
    return 0


# ------------------------------------------- fresh-keywords (جولة v0.1.61)
def cmd_fresh_keywords(cfg, trends_json, days=7, today=None, as_json=False):
    """رتّب كلمات رائجة اليوم من بيانات ترند (بلا أرقام مخترعة).

    تغليف رقيق فوق `lib.fresh_keywords`: ملف ترندات
    (--trends-json) ونافذة حداثة (--days، الافتراضي 7)
    وتاريخ مرجعي اختياري (--today بصيغة YYYY-MM-DD).
    خروج 0 عند النجاح، و2 على مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر ترتيب بيانات صريحة.
    text = _read_growth_text_file(trends_json, "ملف الترندات")
    if text is None:
        return 2
    try:
        result = fresh_keywords_lib.fresh_keywords(
            text, days=days, today=today)
    except (ValueError, TypeError) as e:
        print("مدخل الكلمات الطازجة غير صالح: %s" % e)
        return 2
    if as_json:
        print(fresh_keywords_lib.to_json(result), end="")
    else:
        print(fresh_keywords_lib.format_report(result))
    return 0


# ------------------------------------------- topical-authority (جولة v0.1.61)
def cmd_topical_authority(cfg, library_json, topics_json=None,
                          as_json=False):
    """قس سلطة مكتبة القصص الموضوعية وحدّد فجوات التغطية.

    تغليف رقيق فوق `lib.topical_authority`: ملف مكتبة
    (--library-json) وخريطة مواضيع اختيارية (--topics-json).
    خروج 0 عند النجاح، و2 على مدخل فاسد. --json خالص.
    """
    del cfg  # الإعداد غير مستخدم: الأمر قياس مكتبة صريحة.
    text = _read_growth_text_file(library_json, "ملف مكتبة القصص")
    if text is None:
        return 2
    topic_map = None
    if topics_json is not None:
        topic_map = _load_json_file(topics_json, "ملف خريطة المواضيع")
        if topic_map is None:
            return 2
        if not isinstance(topic_map, dict):
            print("ملف خريطة المواضيع يجب أن يحوي قاموسًا واحدًا")
            return 2
    try:
        result = topical_authority_lib.topical_authority(
            text, topic_map=topic_map)
    except (ValueError, TypeError) as e:
        print("مدخل السلطة الموضوعية غير صالح: %s" % e)
        return 2
    if as_json:
        print(topical_authority_lib.to_json(result), end="")
    else:
        print(topical_authority_lib.format_report(result))
    return 0


# الأوامر التجارية (جولة v0.1.43): كل ما ينتج/ينشر/يبيع — تُغلق
# بعد انتهاء فترة التجربة (30 يومًا من أول تشغيل) بلا ترخيص
# مدفوع. الأوامر غير المذكورة هنا (قراءة/تشخيص/صيانة/إعداد)
# معفاة ولا تبدأ ساعة التجربة. `run --demo` معفى أيضًا (طريق
# التقييم للمستخدم الجديد) — يُفحص في main() لا هنا.
# الأوامر المُبوَّبة بالنجمة (جولة v0.1.48): الثمانية فقط —
# run/produce/assemble/publish/batch/daily/long-video/client-run.
# تُتخطى البوابة مع --dry-run؛ وتسري بغض النظر عن --noncommercial
# (ليست بوابة تجارية). doctor/license/--help بلا بوابة بطبيعتها.
STAR_GATED_COMMANDS = frozenset((
    "run", "produce", "assemble", "publish", "batch", "daily",
    "long-video", "client-run", "quick",
))


COMMERCIAL_COMMANDS = frozenset((
    "run", "produce", "assemble", "long-video", "long-narration",
    "audiobook",
    "daily", "batch", "run-queue", "publish", "schedule",
    "client-run", "process-queue", "orders", "script", "thumbnail",
    "quote-cards", "scene-plan", "ideas", "fix-audio", "grade",
    "trim", "fx", "karaoke-ass", "srt-ass", "whisper-ass",
    "manifest", "avatar-job", "ab", "ab-results", "shorts-cut",
    "reframe", "preview", "request", "quick",
))

# ------------------------------------------- أوامر الموجة ب (جولة v0.1.63)
# أغلفة رقيقة فوق وحدات الموجة أ — بلا منطق جديد هنا؛ المنطق في
# lib/. كل أمر يرجع رمز خروج من ع1 ويطبع عبر lib/cli_output.py
# عند --json (وثيقة JSON واحدة على stdout)، وسطورًا بشرية عربية
# بلا --json. الاستيرادات كسولة داخل الدوال حيث أمكن.
#
# انحرافات موثقة عن الخطة (لا دالة لها في وحدات الموجة أ):
# - حالة الفريق: لا تحميل/حفظ لها في lib/team_file.py، فيحفظها
#   الأمر في runs/team-state.json (0600، كتابة ذرية).
# - حدود الاستخدام: لا دالة حفظ في lib/usage_caps.py، فيكتب الأمر
#   ~/.qisas-studio/usage-caps.json بنفسه (0600، كتابة ذرية).
# - wait/wait-job: لا دالة انتظار في الوحدات، فالاستطلاع حلقة
#   صغيرة هنا فوق get_job (بلا منطق قرار جديد).
# - control: بلا معالج موصَّل، فيرجع run_control ملخص الفعل
#   والهدف بعد التحقق منهما (لا ينفّذ فعلًا حقيقيًا).
# - switch-model: لا حفظ للنموذج المختار في الوحدات، فالأمر
#   يتحقق من المحرك وصحته فقط (بلا تغيير إعداد دائم).


def _new_output(args):
    """Output عقد CLI الموحّد من رايتي الجذر --json/--quiet."""
    from lib import cli_output as _cli_output
    return _cli_output.Output(
        json_mode=bool(getattr(args, "json", False)),
        quiet=bool(getattr(args, "quiet", False)))


def _friendly_error(e):
    """رسالة خطأ عربية لاستثناءات الإدخال/الإخراج وJSON.

    الأوامر الجديدة (موجات مسح 13 ديسمبر) كانت تطبع str(e) خامًا:
    «[Errno 2] No such file or directory: 'None'» عند غياب --file —
    إنجليزية ومضللة. هنا: غياب الملف يُسمّى، وعدم تمريره يُقال،
    وJSON المشوّه يُحدَّد موضعه؛ أما أخطاء المكتبات العربية فتمر
    كما هي.
    """
    if isinstance(e, FileNotFoundError):
        if e.filename and e.filename != "None":
            return "الملف غير موجود: %s" % e.filename
        return "لم يُمرَّر ملف — هذا الفعل يحتاج --file (أو --spec)"
    if isinstance(e, PermissionError):
        return "لا صلاحية لقراءة/كتابة: %s" % (e.filename or "?")
    if isinstance(e, IsADirectoryError):
        return "المسار مجلد لا ملف: %s" % (e.filename or "?")
    if isinstance(e, json.JSONDecodeError):
        return ("JSON غير صالح (سطر %d، عمود %d) — تحقق من "
                "صيغة الملف/القيمة" % (e.lineno, e.colno))
    if isinstance(e, TypeError) and "JSON object" in str(e):
        return "قيمة JSON ناقصة — مرّر الخيار المطلوب بصيغة JSON"
    if isinstance(e, OSError):
        return "تعذّرت عملية ملف%s (رمز %s)" % (
            (": " + e.filename) if e.filename else "", e.errno)
    return str(e)

def _emit_ok(out, doc, human=None):
    """أصدر نجاح أمر نواة (جولة CLI-Anything، المرحلة 1): في وضع
    --json وثيقة واحدة عبر `Output.result`؛ وإلا اطبع السطر
    البشري (إن وُجد) كما كان. يرجع 0 دائمًا. `out=None` يعني
    الوضع البشري القديم بلا أي تغيير."""
    if out is not None and out.json_mode:
        out.result(doc)
    elif human is not None:
        print(human)
    return 0


def _emit_err(out, message, hint=None, code=1, human=None):
    """أصدر خطأ أمر نواة برمز الجدول (المرحلة 1): في وضع --json
    وثيقة خطأ واحدة عبر `Output.error` (وتُرجع الرمز)؛ وإلا اطبع
    الرسالة على stdout كما كان (لا stderr — سلوك المعالجات
    القديمة) ثم التلميح إن وُجد، وارجع الرمز. `human=False`
    يعني الرسالة طُبعت أصلًا (مثل `_print_translated`) فلا
    تُطبع مرة ثانية؛ و`human=<نص>` يطبع ذلك النص بدل الرسالة.
    `out=None` يعني الوضع البشري القديم بلا أي تغيير. `human=False`
    يعني الرسالة طُبعت أصلًا (مثل `_print_translated` أو كتلة
    متعددة الأسطر) فلا يُطبع شيء إطلاقًا في الوضع البشري."""
    if out is not None and out.json_mode:
        return out.error(message, hint=hint, code=code)
    if human is False:
        return code
    print(human if human is not None else message)
    if hint:
        print(hint)
    return code


@contextlib.contextmanager
def _json_capture(out):
    """في وضع --json: التقط stdout أثناء تنفيذ فرع أمر نواة، ثم
    أصدر وثيقة JSON الواحدة فقط (آخر سطر) — فمطبوعات التقدم
    البشرية داخل المعالجات القديمة لا تكسر العقد. في الوضع
    البشري لا يفعل شيئًا. إن لم يُصدر الفرع وثيقة (مسار فوّت
    التوصيل) تُطبع وثيقة خطأ داخلي صريحة بدل الصمت — واختبارات
    العقد تمسك أي مسار كهذا."""
    if out is None or not out.json_mode:
        yield
        return
    buf = io.StringIO()
    old_stdout = sys.stdout
    sys.stdout = buf
    try:
        yield
    finally:
        sys.stdout = old_stdout
        lines = [ln for ln in buf.getvalue().splitlines() if ln.strip()]
        doc = None
        if lines:
            try:
                parsed = json.loads(lines[-1])
                if isinstance(parsed, dict) and "ok" in parsed:
                    doc = lines[-1]
            except ValueError:
                doc = None
        if doc is None:
            doc = json.dumps(
                {"ok": False,
                 "error": "internal: missing result document",
                 "hint": "أبلغ عن هذا الخطأ مع اسم الأمر",
                 "exitCode": 1}, ensure_ascii=False, allow_nan=False)
        print(doc)


_SKILLGEN_BEGIN = "<!-- BEGIN GENERATED COMMANDS (skillgen) -->"
_SKILLGEN_END = "<!-- END GENERATED COMMANDS (skillgen) -->"


def _splice_skillgen_section(text, header, section):
    """حدّث ترويسة النسخة وقسم الأوامر المولّد في نص SKILL.md.

    يرجع (النص الجديد، تغيّر؟). الترويسة تُستبدل في مكانها
    (سطر `> نسخة الاستوديو: v...`)؛ والقسم المولّد يُستبدل
    بين العلامتين إن وُجدتا، وإلا يُدرج قبل أول `## ` (بعد
    كتلة الترويسة). (المرحلة 3 — جولة CLI-Anything.)
    """
    import re
    new_text = re.sub(r"^> نسخة الاستوديو: v[^\n]*$",
                      header, text, count=1, flags=re.M)
    changed = new_text != text
    marked = "%s\n%s\n%s" % (_SKILLGEN_BEGIN, section, _SKILLGEN_END)
    if _SKILLGEN_BEGIN in new_text:
        pattern = re.compile(re.escape(_SKILLGEN_BEGIN) + r".*?"
                             + re.escape(_SKILLGEN_END), re.S)
        newer, n = pattern.subn(marked, new_text, count=1)
        if n:
            changed = changed or newer != new_text
            return newer, changed
    lines = new_text.splitlines(keepends=True)
    insert_at = None
    for i, line in enumerate(lines):
        if line.startswith("## "):
            insert_at = i
            break
    if insert_at is None:
        insert_at = len(lines)
    lines.insert(insert_at, marked + "\n\n")
    return "".join(lines), True


def _skillgen_write(skill_path, schema, version):
    """نفّذ `skillgen --write` على ملف SKILL.md بالمسار المعطى.

    يرجع (تغيّر؟، تقرير الانحراف بعد الكتابة). ترويسة القسم
    المولّد تُسقط (الترويسة تُحدَّث في مكانها أصلًا) حتى لا
    تتكرر.
    """
    from lib import skillgen as _skillgen
    from lib import help_ar as _help_ar
    with open(skill_path, encoding="utf-8") as f:
        skill_text = f.read()
    header = _skillgen.render_version_header(version)
    section = _skillgen.render_skill_commands_section(
        schema, _help_ar.COMMANDS, version)
    sec_lines = section.splitlines()
    if sec_lines and sec_lines[0].startswith("> نسخة الاستوديو:"):
        section = "\n".join(sec_lines[1:]).lstrip("\n")
    new_text, changed = _splice_skillgen_section(
        skill_text, header, section)
    if changed:
        with open(skill_path, "w", encoding="utf-8") as f:
            f.write(new_text)
    # التقرير على النص بعد الكتابة: ok تعني «الملف الآن
    # متزامن» لا «كان منحرفًا قبل الإصلاح».
    return changed, _skillgen.drift_report(schema, new_text)


def _runs_dir_of(cfg):
    """مجلد التشغيل runs/ من الإعداد."""
    return expand(cfg["paths"]["runs_dir"])


def _team_state_path(cfg):
    """مسار ملف حالة الفريق المحفوظة (runs/team-state.json)."""
    return os.path.join(_runs_dir_of(cfg), "team-state.json")


def _load_team_state(cfg):
    """اقرأ حالة الفريق المحفوظة؛ غيابها = حالة فارغة."""
    from lib import team_file as _team_file
    path = _team_state_path(cfg)
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return _team_file.empty_state()
    if not isinstance(data, dict):
        return _team_file.empty_state()
    data.setdefault("teams", {})
    data.setdefault("bots", {})
    return data


def _save_team_state(cfg, state):
    """احفظ حالة الفريق ذريًا بصلاحية 0600."""
    path = _team_state_path(cfg)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=2, allow_nan=False)
        fh.write("\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def _usage_caps_path():
    """مسار ملف حدود الاستخدام (~/.qisas-studio/usage-caps.json)."""
    return os.path.join(os.path.expanduser("~"), ".qisas-studio",
                        "usage-caps.json")


def _save_usage_caps(updates):
    """احفظ تحديثات حدود الاستخدام ذريًا بصلاحية 0600.

    قيمة 0 أو None تمسح الحد (بلا حد)؛ والباقي يُكتب كما هو.
    يرجع محتوى الملف بعد الحفظ.
    """
    path = _usage_caps_path()
    try:
        with open(path, encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        raw = {}
    if not isinstance(raw, dict):
        raw = {}
    for key, value in updates.items():
        if value is None or value == 0:
            raw.pop(key, None)
        else:
            raw[key] = value
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(raw, fh, ensure_ascii=False, indent=2, allow_nan=False)
        fh.write("\n")
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)
    return raw


def _parse_feature_value(text):
    """فسّر قيمة مفتاح مزايا نصية: true/false/عدد/نص."""
    low = text.strip().lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return int(text)
    except ValueError:
        pass
    return text


def _parse_recipe_step(text):
    """فسّر خطوة وصفة بصيغة «الاسم: الأمر...» إلى قاموس."""
    import shlex
    if ":" not in text:
        raise ValueError(
            "صيغة الخطوة: «الاسم: الأمر...» (وصل: %s)" % text)
    name, command = text.split(":", 1)
    parts = shlex.split(command.strip())
    if not name.strip() or not parts:
        raise ValueError(
            "الخطوة تحتاج اسمًا وأمرًا غير فارغين (وصل: %s)" % text)
    return {"name": name.strip(), "command": parts}


_JOB_TERMINAL = ("done", "failed", "skipped", "reused", "cancelled")

# حالات المهمة (done/failed/...) ← حالات الانتظار
# (completed/idle/...) التي يفهمها wait_outcome_for_state.
_JOB_STATE_TO_WAIT_STATE = {
    "done": "completed",
    "failed": "failed",
    "skipped": "idle",
    "reused": "idle",
    "cancelled": "failed",
}


def _wait_outcome(status):
    """حوّل حالة مهمة منتهية إلى نتيجة انتظار (بند 19)."""
    from lib import job_registry as _job_registry
    wait_state = _JOB_STATE_TO_WAIT_STATE.get(status)
    if wait_state is None:
        return "timed-out"
    return _job_registry.wait_outcome_for_state(wait_state)


def _poll_job(cfg, job_id, timeout, poll_interval):
    """استطلع مهمة حتى تنتهي أو تنتهي المهلة.

    يرجع (المهمة أو None، انتهت؟). مهمة منتهية أصلًا ترجع فورًا.
    """
    from lib import job_registry as _job_registry
    runs_dir = _runs_dir_of(cfg)
    deadline = time.monotonic() + max(0.0, float(timeout))
    job = _job_registry.get_job(runs_dir, job_id)
    while job is not None and job.get("status") not in _JOB_TERMINAL:
        if time.monotonic() >= deadline:
            return job, False
        time.sleep(max(0.0, float(poll_interval)))
        job = _job_registry.get_job(runs_dir, job_id)
    return job, job is not None


def cmd_approval(args, out):
    """approval show|set — مستويات الموافقة الخمسة (ع3).

    show يطبع المستوى والوضع والمنح؛ وset يضبط --level أو
    --mode أو --custom (ACTION=DECISION). خروج 2 على مدخل باطل.
    """
    from lib import approval as _approval
    if args.approval_cmd == "show":
        state = _approval.show()
        return _approval_show_result(state, out)
    if args.approval_cmd in ("guidance", "breaker", "parked"):
        return _cmd_approval_review_guard(args, out)
    gate = _approval.ApprovalGate()
    changed = []
    try:
        if getattr(args, "level", None):
            gate.set_level(args.level)
            changed.append("level=%s" % args.level)
        if getattr(args, "mode", None):
            gate.set_mode(args.mode)
            changed.append("mode=%s" % args.mode)
        for item in getattr(args, "custom", None) or []:
            if "=" not in item:
                return out.error(
                    "صيغة custom غير صالحة: %s (الصيغة ACTION=DECISION)"
                    % item,
                    hint="مثال: --custom publish=ask",
                    code=2)
            action, decision = item.split("=", 1)
            gate.set_custom_action(action.strip(), decision.strip())
            changed.append("custom %s=%s"
                           % (action.strip(), decision.strip()))
    except _approval.ApprovalError as e:
        return out.error(str(e), code=2)
    if not changed:
        return out.error("حدد ما يُضبط: --level أو --mode أو --custom",
                         hint="مثال: approval set --level auto",
                         code=2)
    state = _approval.show()
    state = dict(state)
    state["changed"] = changed
    out.result(state, human_lines=[
        "مستوى الموافقة: %s" % state["level"],
        "الوضع: %s" % state["mode"],
        "ما تغيّر: %s" % "، ".join(changed),
    ])
    return 0


def _cmd_approval_review_guard(args, out):
    """approval guidance|breaker|parked — حارس المراجعة (OpenWorker).

    guidance: إرشاد مراجعة لكل دور (≤2400 حرف، لا يمنح وصولًا).
    breaker: قاطع الرفض المتكرر (status/reset/deny).
    parked: صندوق الأسئلة غير المراقبة (list/resolve).
    """
    from lib import review_guard as _rg
    try:
        if args.approval_cmd == "guidance":
            if getattr(args, "role", None) and \
                    getattr(args, "text", None) is not None:
                entry = _rg.set_guidance(args.role, args.text)
                out.result(entry, human_lines=[
                    "إرشاد الدور %s: %s" % (
                        args.role,
                        "مُسح" if entry.get("cleared")
                        else "حُفظ (بصمة %s، لا يمنح وصولًا)"
                        % entry["fingerprint"])])
                return 0
            data = _rg.get_guidance(getattr(args, "role", None))
            if getattr(args, "role", None):
                data = {args.role: data} if data else {}
            out.result({"guidance": data}, human_lines=[
                "إرشادات مراجعة: %d دور" % len(data)] + [
                "%s: %s" % (r, e["text"][:80])
                for r, e in sorted(data.items())])
            return 0
        if args.approval_cmd == "breaker":
            action = getattr(args, "breaker_cmd", None) or "status"
            if action == "reset":
                status = _rg.reset_breaker()
            elif action == "deny":
                status = _rg.record_denial()
            else:
                status = _rg.breaker_status()
            out.result({"breaker": status}, human_lines=[
                "قاطع الرفض المتكرر: %s (رفض متتالٍ %d/%d)" % (
                    "مقطوع — الموافقة التلقائية موقوفة"
                    if status["tripped"] else "سليم",
                    status["consecutive_denials"],
                    status["threshold"])])
            return 0
        # parked
        action = getattr(args, "parked_cmd", None) or "list"
        if action == "resolve":
            item = _rg.resolve_parked(
                args.item_id, args.resolution,
                context=getattr(args, "context", None))
            out.result({"parked": item}, human_lines=[
                "حُلّ %s: %s (%s)" % (item["id"], item["action"],
                                      item["resolution"])])
            return 0
        items = _rg.list_parked()
        out.result({"parked": items}, human_lines=[
            "أسئلة مركونة بانتظار إنسان: %d" % len(items)] + [
            "%s: %s (%s) — %s" % (i["id"], i["action"], i["scope"],
                                  i["reason"]) for i in items])
        return 0
    except _rg.ReviewGuardError as e:
        return out.error(str(e), code=2)


def _approval_show_result(state, out):
    """نتيجة موحدة لأمر approval show."""
    out.result({"level": state["level"], "mode": state["mode"],
                "custom": state["custom"], "grants": state["grants"]},
               human_lines=[
                   "مستوى الموافقة: %s" % state["level"],
                   "الوضع: %s" % state["mode"],
                   "منح دائمة/جلسة: %d" % len(state["grants"]),
               ])
    return 0


def cmd_team(cfg, args, out):
    """team apply|export|check — ملف الفريق الإعلاني (ع17).

    apply يطبع الخطة ثم يطبّقها (--dry-run للخطة فقط، و--prune
    للحذف في فرق prune: true)؛ وcheck خروج 6 إن كان شيء
    سيتغيّر؛ وexport يطبع الحالة المحفوظة. إعادة التطبيق بلا
    تغييرات تطبع `No changes.`. و``${STUDIO_HOME}`` في حقول
    ``cwd`` داخل الملف يُحلّ إلى جذر الاستوديو (مجلد
    ``studio.py`` نفسه) إن لم يكن المتغير معرَّفًا أصلًا —
    فيعمل المثال المشحون ``examples/team.yaml`` على أي جهاز
    بلا تعديل.
    """
    from lib import team_file as _team_file
    # جذر الاستوديو افتراضيًا لـ ${STUDIO_HOME} في cwd — قيمة
    # معرَّفة صراحة من المستخدم تُحترم (setdefault لا يتجاوزها).
    os.environ.setdefault("STUDIO_HOME", STUDIO_DIR)
    if args.team_cmd == "export":
        state = _load_team_state(cfg)
        data = _team_file.export_state(state)
        lines = ["الفرق: %d — البوتات: %d"
                 % (len(data["teams"]), len(data["bots"]))]
        for team in data["teams"]:
            lines.append("فريق: %s" % team.get("name"))
        for bot in data["bots"]:
            lines.append("بوت: %s (فريق %s)"
                         % (bot.get("name"), bot.get("team")))
        out.result(data, human_lines=lines)
        return 0
    try:
        data = _team_file.load_team_file(expand(args.file))
    except FileNotFoundError:
        return out.error("ملف الفريق غير موجود: %s" % args.file,
                         code=7)
    except OSError as e:
        return out.error("تعذر قراءة ملف الفريق: %s" % e, code=1)
    except _team_file.TeamFileError as e:
        return out.error(str(e), code=getattr(e, "exit_code", 2) or 2)
    state = _load_team_state(cfg)
    if args.team_cmd == "check":
        try:
            changed = _team_file.check(data, state)
        except _team_file.TeamFileError as e:
            return out.error(str(e), code=getattr(e, "exit_code", 2) or 2)
        out.result({"changed": bool(changed)},
                   human_lines=["سيتغيّر شيء عند التطبيق"
                                if changed else "No changes."])
        return 6 if changed else 0
    try:
        result = _team_file.apply(data, state, dry_run=args.dry_run,
                                  prune=args.prune)
    except _team_file.TeamFileError as e:
        return out.error(str(e), code=getattr(e, "exit_code", 2) or 2)
    except _team_file.TeamApplyError as e:
        if getattr(e, "state", None) is not None:
            _save_team_state(cfg, e.state)
        return out.error(str(e),
                         hint="أُنجز جزء من التطبيق — أعد التطبيق "
                              "ليكمل من حيث توقف",
                         code=1)
    if not args.dry_run:
        _save_team_state(cfg, result["state"])
    applied = result.get("applied") or []
    lines = [result.get("message") or ""]
    for action in applied:
        if isinstance(action, dict):
            lines.append("- %s" % (action.get("detail")
                                   or action.get("name") or "؟"))
    out.result({"changed": bool(result.get("changed")),
                "message": result.get("message"),
                "applied": applied},
               human_lines=lines)
    return 0


def cmd_routines(cfg, args, out):
    """routines ledger|missed — سجل وقوعات الروتينات (ع4).

    ledger يعرض سطور السجل (بفلترة اختيارية)؛ وmissed يلخّص
    الوقوعات الفائتة وعددها المنهار.
    """
    from lib import schedule_watch as _schedule_watch
    runs_dir = _runs_dir_of(cfg)
    if args.routines_cmd == "ledger":
        entries = _schedule_watch.read_ledger(
            runs_dir, routine=args.routine, state=args.state,
            limit=args.limit)
        lines = [_schedule_watch.format_ledger_entry(e)
                 for e in entries] or ["لا وقوعات مسجلة بعد"]
        out.result({"entries": entries, "count": len(entries)},
                   human_lines=lines)
        return 0
    entries = _schedule_watch.read_ledger(
        runs_dir, routine=args.routine, state="missed",
        limit=args.limit)
    collapsed = sum(int(e.get("count") or 1) for e in entries)
    lines = [_schedule_watch.format_missed_summary(entries)]
    for e in entries:
        lines.append(_schedule_watch.format_missed_entry(e))
    out.result({"entries": entries, "count": len(entries),
                "collapsed": collapsed},
               human_lines=lines)
    return 0


def cmd_check_back(cfg, args, out):
    """check-back add|list|cancel — متابعة مؤجلة لمرة واحدة.

    add يقبل --due بصيغة ISO أو --in-minutes؛ وlist يفلتر
    بالتشغيل/العامل/الحالة؛ وcancel يلغي معلَّقًا (7 إن غاب).
    """
    from lib import check_back as _check_back
    runs_dir = _runs_dir_of(cfg)
    if args.check_back_cmd == "list":
        try:
            records = _check_back.list_check_backs(
                runs_dir, run_id=args.run_id, worker=args.worker,
                status=args.status)
        except _check_back.CheckBackError as e:
            return out.error(str(e), code=2)
        pending = _check_back.count_pending(
            runs_dir, run_id=args.run_id, worker=args.worker)
        lines = ["%s — %s — %s — يستحق %s"
                 % (r.get("id"), r.get("run_id"), r.get("status"),
                    str(r.get("due") or "")[:19])
                 for r in records] or ["لا check-backs مسجلة"]
        out.result({"check_backs": records, "count": len(records),
                    "pending": pending},
                   human_lines=lines)
        return 0
    if args.check_back_cmd == "cancel":
        record = _check_back.cancel_check_back(runs_dir, args.id)
        if record is None:
            return out.error("لا يوجد check-back بهذا المعرف: %s"
                             % args.id,
                             code=7)
        out.result({"check_back": record},
                   human_lines=["أُلغي check-back %s (الحالة: %s)"
                                % (record.get("id"),
                                   record.get("status"))])
        return 0
    due = args.due
    if due is None and args.in_minutes is not None:
        from datetime import datetime as _datetime
        from datetime import timedelta as _timedelta
        try:
            from zoneinfo import ZoneInfo as _ZoneInfo
            _cairo = _ZoneInfo("Africa/Cairo")
        except Exception:
            _cairo = None
        now = _datetime.now(_cairo) if _cairo else _datetime.now()
        due = now + _timedelta(minutes=args.in_minutes)
    if due is None:
        return out.error("حدد الموعد: --due بصيغة ISO أو --in-minutes",
                         hint="مثال: --in-minutes 5",
                         code=2)
    try:
        record = _check_back.add_check_back(
            runs_dir, args.run_id, args.worker, due, note=args.note)
    except _check_back.CheckBackError as e:
        return out.error(str(e), code=2)
    out.result({"check_back": record},
               human_lines=["أُضيف check-back %s — يستحق %s"
                            % (record.get("id"),
                               str(record.get("due") or "")[:19])])
    return 0


def cmd_usage_caps(cfg, args, out):
    """usage caps show|set — حدود الاستخدام (ع9).

    show يعرض الحدود والمجاميع الجارية؛ وset يكتب حدًا واحدًا
    أو أكثر (0 يمسح الحد). متغيرات البيئة QISAS_USAGE_CAP_*
    تفوز على الملف عند العرض.
    """
    from lib import usage_caps as _usage_caps
    if args.caps_cmd == "show":
        caps = _usage_caps.load_caps(studio_root=STUDIO_DIR)
        usage = _usage_caps.current_totals(studio_root=STUDIO_DIR)
        lines = _usage_caps.format_caps(caps, usage).split("\n")
        out.result({"caps": caps, "usage": usage},
                   human_lines=lines)
        return 0
    updates = {}
    for key, attr in (("dailyUsd", "daily_usd"),
                      ("monthlyUsd", "monthly_usd"),
                      ("dailyTokens", "daily_tokens"),
                      ("monthlyTokens", "monthly_tokens")):
        value = getattr(args, attr, None)
        if value is not None:
            updates[key] = value
    if getattr(args, "stops", None):
        updates["stops"] = args.stops
    if not updates:
        return out.error("حدد حدًا واحدًا على الأقل لضبطه",
                         hint="مثال: usage caps set --daily-usd 5",
                         code=2)
    _save_usage_caps(updates)
    caps = _usage_caps.load_caps(studio_root=STUDIO_DIR)
    lines = _usage_caps.format_caps(caps).split("\n")
    out.result({"caps": caps, "saved": updates},
               human_lines=lines)
    return 0


def cmd_models(args, out):
    """models list|health — سجل محركات النماذج (بند 9).

    list يعرض المحركات المسجلة؛ وhealth يعرض صحة كل محرك
    (محرك مجهول يتدهور إلى «غير متاح» ولا يرمي أبدًا).
    """
    from lib import model_driver as _model_driver
    _model_driver.register_builtin_drivers()
    if args.models_cmd == "list":
        names = _model_driver.list_drivers()
        health = _model_driver.driver_health_all()
        lines = ["المحركات: %d" % len(names)]
        for name in names:
            info = health.get(name) or {}
            lines.append("- %s: %s"
                         % (name, "متاح" if info.get("available")
                            else "غير متاح (%s)"
                            % (info.get("reason") or "؟")))
        out.result({"drivers": names, "health": health},
                   human_lines=lines)
        return 0
    health = _model_driver.driver_health_all()
    lines = []
    for name in sorted(health):
        info = health[name]
        lines.append("- %s: %s"
                     % (name, "متاح" if info.get("available")
                        else "غير متاح (%s)"
                        % (info.get("reason") or "؟")))
    out.result({"health": health}, human_lines=lines or ["لا محركات"])
    return 0


def cmd_round_pack(cfg, args, out):
    """round-pack export|import|review — حزم الجولات (ع15).

    export يبني ملف .md واحدًا (أسراره منظفة ومعدودة)؛ وimport
    يستورد بعد المراجعة (بلا استبدال إلا بـ--force)؛ وreview
    يتحقق بلا كتابة (خروج 8 عند رفض الحزمة).
    """
    from lib import round_pack as _round_pack
    if args.pack_cmd == "export":
        try:
            summary = _round_pack.export_pack(
                expand(args.dir), args.files or [],
                name=args.name, version=args.version or VERSION,
                changes=args.change or [], tests=args.test or [],
                out_path=expand(args.out))
        except _round_pack.PackError as e:
            return out.error(str(e), code=2)
        out.result(summary, human_lines=[
            "صُدّرت الحزمة: %s" % summary["path"],
            "الملفات: %d — الحجم: %d بايت — أسرار نُظّفت: %d"
            % (summary["files"], summary["total_bytes"],
               summary["secrets_scrubbed"]),
        ])
        return 0
    if args.pack_cmd == "import":
        try:
            summary = _round_pack.import_pack(
                expand(args.pack), expand(args.dest),
                allow_overwrite=args.force)
        except _round_pack.PackError as e:
            return out.error(str(e), code=2)
        out.result(summary, human_lines=[
            "استُوردت الحزمة «%s» (%s) إلى %s"
            % (summary.get("pack"), summary.get("version"),
               expand(args.dest)),
            "الملفات: %s" % ", ".join(summary.get("files") or []),
        ])
        return 0
    review = _round_pack.review_pack(expand(args.pack))
    lines = list(review.get("summary_lines") or [])
    for warning in review.get("warnings") or []:
        lines.append("تحذير: %s" % warning)
    for error in review.get("errors") or []:
        lines.append("خطأ: %s" % error)
    out.result(review, human_lines=lines)
    return 0 if review.get("ok") else 8


def cmd_handoffs(cfg, args, out):
    """handoffs list — تسليمات المنسّق وحالاتها (ع4)."""
    from lib import job_registry as _job_registry
    try:
        records = _job_registry.list_deliveries(
            _runs_dir_of(cfg), state=args.state, limit=args.limit)
    except _job_registry.JobRegistryError as e:
        return out.error(str(e), code=2)
    text = _job_registry.format_deliveries(records)
    out.result({"deliveries": records, "count": len(records)},
               human_lines=text.split("\n"))
    return 0


def cmd_keys(args, out):
    """keys set|test|rotate|list — الأسرار كتابة فقط (ع12).

    المفتاح عبر --token-file فقط — أبدًا --token على سطر
    الأوامر (يُرفض برمز 2). set/test يجريان استدعاء اختبار
    واحدًا؛ والمرفوض لا يُحفظ. list يعرض الأسماء والوجود
    فقط — أبدًا القيم.
    """
    from lib import secret_guard as _secret_guard
    if args.keys_cmd == "list":
        try:
            entries = _secret_guard.list_keys()
        except _secret_guard.KeyStoreError as e:
            return out.error(str(e), code=1)
        lines = ["المفاتيح المحفوظة: %d" % len(entries)]
        for entry in entries:
            lines.append("- %s (%s): موجود"
                         % (entry.get("name"),
                            entry.get("provider") or "custom"))
        out.result({"keys": entries, "count": len(entries)},
                   human_lines=lines)
        return 0
    if getattr(args, "token", None) is not None:
        return out.error(
            "لا تمرّر المفتاح في سطر الأوامر أبدًا — ضعه في ملف "
            "ومرّر مساره عبر --token-file",
            hint="مثال: keys set --name gemini "
                 "--token-file /tmp/token.txt",
            code=2)
    if args.keys_cmd == "test":
        try:
            value = _secret_guard.read_token_file(
                expand(args.token_file))
        except _secret_guard.KeyStoreError as e:
            return out.error(str(e), code=2)
        ok, message = _secret_guard.test_key(args.provider, value)
        out.result({"provider": args.provider, "ok": bool(ok),
                    "message": message},
                   human_lines=[message])
        return 0 if ok else 1
    try:
        value = _secret_guard.read_token_file(expand(args.token_file))
    except _secret_guard.KeyStoreError as e:
        return out.error(str(e), code=2)
    try:
        if args.keys_cmd == "set":
            entry = _secret_guard.set_key(
                args.name, value, provider=args.provider)
        else:
            entry = _secret_guard.rotate_key(args.name, value)
    except _secret_guard.KeyTestError as e:
        return out.error(str(e),
                         hint="المفتاح الذي يرفضه المزوّد لا يُحفظ",
                         code=1)
    except _secret_guard.KeyStoreError as e:
        return out.error(str(e), code=7)
    except ValueError as e:
        return out.error(str(e), code=2)
    verb = "حُفظ المفتاح" if args.keys_cmd == "set" else "دُوّر المفتاح"
    out.result({"key": entry},
               human_lines=["%s «%s» (%s)"
                            % (verb, entry.get("name"),
                               entry.get("provider"))])
    return 0


def cmd_sentinel(cfg, args, out):
    """sentinel — فاحص صحة يقرأ فقط ويجمّع الأعطال (ع14).

    يقرأ runs/jobs.jsonl وسجلات التشغيل قراءة فقط، ويكتب
    القضايا خارج مجلد البيانات. --out داخل البيانات أو git
    مرفوض. خروج 0 دائمًا عند نجاح الفحص.
    """
    from lib import sentinel as _sentinel
    data_dir = expand(args.data_dir) if args.data_dir else STUDIO_DIR
    out_dir = expand(args.out) if args.out else None
    try:
        code, summary = _sentinel.run_sentinel(
            data_dir, out_dir=out_dir,
            json_mode=bool(getattr(args, "json", False)), once=True)
    except _sentinel.SentinelError as e:
        return out.error(str(e), code=2)
    scanned = summary.get("scanned") or {}
    out.result(summary, human_lines=[
        "الفحص: %s" % ("تغيّرت المصادر" if summary.get("changed")
                       else "لا تغيير في المصادر"),
        "قضايا جديدة: %s — الإجمالي: %s"
        % (summary.get("new_issues"), summary.get("total_issues")),
        "فُحص: %s مهمة، %s سطر سجل"
        % (scanned.get("jobs"), scanned.get("log_lines")),
        "مجلد القضايا: %s" % summary.get("out_dir"),
    ])
    return code


def cmd_control(cfg, args, out):
    """control <verb> — سطح تحكم محدود (بند 17).

    أفعال القراءة تعمل بلا هدف؛ وأفعال التعديل ترفض الهدف
    الصامت (خروج 2)؛ وفعل مجهول مرفوض (خروج 2). بلا معالج
    موصَّل يرجع الفعل ملخص الفعل والهدف بعد التحقق منهما.
    """
    from lib import control_fixture as _control_fixture
    target = None
    if getattr(args, "target", None):
        target = _control_fixture.ControlTarget(
            data_dir=_runs_dir_of(cfg), label=args.target)
    try:
        result = _control_fixture.run_control(args.verb, target=target)
    except _control_fixture.ControlError as e:
        return out.error(str(e), code=2)
    if not isinstance(result, dict):
        result = {"result": result}
    lines = ["الفعل: %s" % result.get("verb", args.verb)]
    if result.get("target"):
        lines.append("الهدف: %s" % result["target"])
    out.result(result, human_lines=lines)
    return 0


def cmd_inspect(cfg, args, out):
    """inspect jobs|runs — قراءات محدودة (بند 19).

    jobs يسرد مهام سجل التشغيل؛ وruns يسرد مجلدات التشغيل
    في runs/.
    """
    from lib import job_registry as _job_registry
    runs_dir = _runs_dir_of(cfg)
    if args.inspect_cmd == "jobs":
        try:
            jobs = _job_registry.list_jobs(
                runs_dir, status=args.status, limit=args.limit)
        except _job_registry.JobRegistryError as e:
            return out.error(str(e), code=2)
        text = _job_registry.format_jobs(jobs)
        out.result({"jobs": jobs, "count": len(jobs)},
                   human_lines=text.split("\n"))
        return 0
    names = []
    try:
        for name in sorted(os.listdir(runs_dir)):
            if os.path.isdir(os.path.join(runs_dir, name)):
                names.append(name)
    except OSError:
        names = []
    lines = ["مجلدات التشغيل في runs/: %d" % len(names)]
    lines.extend("- %s" % name for name in names)
    out.result({"runs": names, "count": len(names)},
               human_lines=lines)
    return 0


def cmd_read_log(cfg, args, out):
    """read-log — اقرأ آخر N مدخلًا من سجل (بند 19).

    الحد الأقصى 200 مدخل. ملف غائب خروج 7.
    """
    from lib import log_reader as _log_reader
    path = (expand(args.file) if args.file
            else os.path.join(_runs_dir_of(cfg), "studio.log"))
    try:
        entries = _log_reader.read_log(path, limit=args.limit)
    except _log_reader.LogReaderError as e:
        message = str(e)
        code = 7 if ("غير موجود" in message or "لا يوجد" in message) \
            else 1
        return out.error(message, code=code)
    lines = [json.dumps(e, ensure_ascii=False, allow_nan=False) for e in entries]
    out.result({"path": path, "entries": entries,
                "count": len(entries)},
               human_lines=lines or ["السجل فارغ"])
    return 0


def cmd_search_log(cfg, args, out):
    """search-log — ابحث في سجل (أول 100 مطابقة، بند 19)."""
    from lib import log_reader as _log_reader
    path = (expand(args.file) if args.file
            else os.path.join(_runs_dir_of(cfg), "studio.log"))
    try:
        matches = _log_reader.search_log(path, args.query,
                                         limit=args.limit)
    except _log_reader.LogReaderError as e:
        message = str(e)
        code = 7 if ("غير موجود" in message or "لا يوجد" in message) \
            else 1
        return out.error(message, code=code)
    lines = [json.dumps(e, ensure_ascii=False, allow_nan=False) for e in matches]
    out.result({"path": path, "query": args.query, "matches": matches,
                "count": len(matches)},
               human_lines=lines or ["لا مطابقات"])
    return 0


def cmd_send_work(cfg, args, out):
    """send-work — سجّل تسليمًا جديدًا بحالة source (ع4/ع11).

    المصدر تسمية ع11 إلزامية؛ والافتراضي مصدر سطر الأوامر.
    """
    from lib import job_registry as _job_registry
    source = args.source or _job_registry.format_source(
        "cli", "send-work", "direct")
    try:
        record = _job_registry.register_delivery(
            _runs_dir_of(cfg), source, kind=args.kind,
            title=args.title)
    except _job_registry.JobRegistryError as e:
        return out.error(str(e), code=2)
    out.result({"delivery": record},
               human_lines=["سُجّل التسليم %s بحالة %s"
                            % (record.get("id"), record.get("state"))])
    return 0


def cmd_wait_job(cfg, args, out):
    """wait-job — انتظر مهمة حتى تنتهي (بند 19).

    النتيجة settled عند انتهاء المهمة، وtimed-out عند انتهاء
    المهلة. خروج 0 عند done، و1 عند فشل/مهلة.
    """
    job, settled = _poll_job(cfg, args.job_id, args.timeout, args.poll)
    if job is None:
        return out.error("لا توجد مهمة بهذا المعرف: %s" % args.job_id,
                         code=7)
    status = job.get("status")
    if settled:
        outcome = _wait_outcome(status)
    else:
        outcome = "timed-out"
    out.result({"job_id": args.job_id, "status": status,
                "outcome": outcome, "settled": bool(settled)},
               human_lines=["المهمة %s: %s (الانتظار: %s)"
                            % (args.job_id, status, outcome)])
    return 0 if status == "done" else 1


def cmd_interrupt_job(cfg, args, out):
    """interrupt-job — قاطع مهمة وشجرتها المفوَّضة (بند 19).

    مهمة غائبة خروج 7؛ ومهمة منتهية أصلًا ترجع بلا تغيير.
    """
    from lib import job_registry as _job_registry
    runs_dir = _runs_dir_of(cfg)
    if _job_registry.get_job(runs_dir, args.job_id) is None:
        return out.error("لا توجد مهمة بهذا المعرف: %s" % args.job_id,
                         code=7)
    changed = _job_registry.interrupt_job(runs_dir, args.job_id)
    out.result({"job_id": args.job_id, "changed": len(changed),
                "jobs": changed},
               human_lines=["قُوطعت المهمة %s — تغيّر %d سجلًا"
                            % (args.job_id, len(changed))])
    return 0


def cmd_switch_model(args, out):
    """switch-model — تحقق من محرك نموذج قبل التبديل (بند 9).

    محرك مجهول خروج 7؛ ومحرك معروف غير متاح يُبلَّغ بلا فشل.
    (لا حفظ دائم للنموذج المختار — لا دالة له في الموجة أ.)
    """
    from lib import model_driver as _model_driver
    _model_driver.register_builtin_drivers()
    driver = _model_driver.get_driver(args.model)
    health = driver.health()
    if (not health.get("available")
            and health.get("reason") == "unknown_driver"):
        return out.error("محرك غير معروف: %s" % args.model,
                         hint="اعرض المحركات بـ: models list",
                         code=7)
    out.result({"model": args.model,
                "available": bool(health.get("available")),
                "health": health},
               human_lines=["النموذج: %s — %s"
                            % (args.model,
                               "متاح" if health.get("available")
                               else "غير متاح (%s)"
                               % (health.get("reason") or "؟"))])
    return 0


def cmd_wait(cfg, args, out):
    """wait — انتظر مهمة مع أحداثها (بند 19).

    كـ wait-job لكنه يعيد أيضًا أحداث المهمة وعلامة
    الاستئناف (resumed). خروج 0 عند settled، و1 عند غيره.
    """
    from lib import log_reader as _log_reader
    runs_dir = _runs_dir_of(cfg)
    job, settled = _poll_job(cfg, args.job_id, args.timeout, args.poll)
    if job is None:
        return out.error("لا توجد مهمة بهذا المعرف: %s" % args.job_id,
                         code=7)
    events = _log_reader.read_job_events(runs_dir, args.job_id,
                                         limit=args.limit)
    resumed = _log_reader.events_resumed(events)
    if settled:
        outcome = _wait_outcome(job.get("status"))
    elif _log_reader.events_settled(events):
        settled = True
        outcome = "settled"
    else:
        outcome = "timed-out"
    out.result({"job_id": args.job_id, "status": job.get("status"),
                "outcome": outcome, "settled": bool(settled),
                "resumed": resumed, "events": events},
               human_lines=["المهمة %s: %s (الانتظار: %s)"
                            % (args.job_id, job.get("status"), outcome)])
    return 0 if outcome == "settled" else 1


def cmd_events(cfg, args, out):
    """events — اقرأ أحداث مهمة (بند 19).

    آخر N حدثًا (افتراضي 200) + علامة الاستئناف من أول حدث.
    مهمة بلا أحداث ترجع قائمة فارغة — بلا خطأ.
    """
    from lib import log_reader as _log_reader
    runs_dir = _runs_dir_of(cfg)
    events = _log_reader.read_job_events(runs_dir, args.job_id,
                                         limit=args.limit)
    resumed = _log_reader.events_resumed(events)
    lines = [json.dumps(e, ensure_ascii=False, allow_nan=False) for e in events]
    out.result({"job_id": args.job_id, "events": events,
                "count": len(events), "resumed": resumed},
               human_lines=lines or ["لا أحداث لهذه المهمة"])
    return 0


def cmd_brief(cfg, args, out):
    """brief show|dismiss — الموجز اليومي (ع16).

    show يعرض حالة الموجز (لا يُنشر موجز فارغ أبدًا)؛ وdismiss
    يرفض صفًا — للمالك فقط (خروج 5 عند ملكية غيره، و7 عند
    صف غائب).
    """
    from lib import daily_brief as _daily_brief
    runs_dir = _runs_dir_of(cfg)
    if getattr(args, "brief_cmd", None) in (None, "show"):
        state = _daily_brief.load_state(runs_dir)
        brief = _daily_brief.build_brief_from_runs(runs_dir)
        text = _daily_brief.render_brief(brief)
        lines = text.split("\n")
        lines.append("")
        lines.append("ملف الموجز: %s"
                     % (state.get("brief_file") or "لم يُسلَّم بعد"))
        lines.append("المنطقة الزمنية: %s"
                     % (state.get("timezone") or "Africa/Cairo"))
        out.result({"empty": bool(_daily_brief.is_empty(brief)),
                    "timezone": state.get("timezone"),
                    "brief_file": state.get("brief_file"),
                    "important_rows": state.get("important_rows") or [],
                    "delivered": state.get("delivered") or {}},
                   human_lines=lines)
        return 0
    state = _daily_brief.load_state(runs_dir)
    rows = [{"id": row_id, "title": row_id, "body": ""}
            for row_id in state.get("important_rows") or []]
    brief = _daily_brief.build_brief(needs_you=rows)
    try:
        brief = _daily_brief.dismiss_row(
            brief, args.row_id, owner=args.owner,
            thread_owner=args.thread_owner)
    except _daily_brief.BriefError as e:
        message = str(e)
        if "للمالك فقط" in message:
            code = 5
        elif "لا يوجد صف" in message:
            code = 7
        else:
            code = 1
        return out.error(message, code=code)
    state["last_dismissals"] = list(brief.get("dismissed") or [])
    _daily_brief.save_state(runs_dir, state)
    out.result({"row_id": args.row_id,
                "dismissed": brief.get("dismissed") or []},
               human_lines=["رُفض الصف %s" % args.row_id])
    return 0


def cmd_workers(cfg, args, out):
    """workers pause|resume|stop — إيقاف العمال (بند 28).

    pause مجمّد قابل للاستئناف؛ وstop نهائي لا يُستأنف بعده
    (خروج 1). --all يطبّق على كل عامل مسجل.
    """
    from lib import job_registry as _job_registry
    runs_dir = _runs_dir_of(cfg)
    actions = {"pause": _job_registry.pause_worker,
               "resume": _job_registry.resume_worker,
               "stop": _job_registry.stop_worker}
    func = actions[args.workers_cmd]
    if args.all:
        workers = sorted(_job_registry.list_workers(runs_dir))
    elif args.worker:
        workers = [args.worker]
    else:
        return out.error("حدد عاملًا بـ --worker أو كل العمال بـ --all",
                         hint="مثال: workers pause --worker doctor",
                         code=2)
    if not workers:
        out.result({"workers": []},
                   human_lines=["لا عمال مسجلون"])
        return 0
    results = []
    try:
        for worker in workers:
            results.append(func(runs_dir, worker))
    except _job_registry.JobRegistryError as e:
        return out.error(str(e), code=1)
    lines = ["%s: %s" % (r.get("worker"), r.get("state"))
             for r in results]
    out.result({"workers": results}, human_lines=lines)
    return 0


def cmd_export_job(cfg, args, out):
    """export --job ID --out DIR — حزمة تشخيصية (بند 32).

    manifest.json + job.json + نصوص (≤2000 رسالة لكلٍّ)،
    أسرار منزوعة. مجلد غير فارغ مرفوض إلا بـ--force.
    مهمة غائبة خروج 7.
    """
    from lib import diagnostic_export as _diagnostic_export
    from lib import job_registry as _job_registry
    runs_dir = _runs_dir_of(cfg)
    job = _job_registry.get_job(runs_dir, args.job)
    if job is None:
        return out.error("لا توجد مهمة بهذا المعرف: %s" % args.job,
                         code=7)
    try:
        manifest = _diagnostic_export.export_job(
            job, expand(args.out), force=args.force)
    except _diagnostic_export.ExportError as e:
        return out.error(str(e), code=1)
    out.result(manifest, human_lines=[
        "صُدّرت حزمة المهمة %s إلى %s"
        % (args.job, expand(args.out)),
        "الملفات: %s — البايتات: %s"
        % (manifest.get("total_files"), manifest.get("total_bytes")),
    ])
    return 0


def cmd_features(args, out):
    """features list|set — مفاتيح المزايا (ع7).

    list يعرض المفاتيح المعروفة بقيمها الفعالة (الغائب مميز
    عن false)؛ وset يدمج مفتاحًا واحدًا (true/false/عدد/نص).
    """
    from lib import features as _features
    if args.features_cmd == "list":
        values = _features.list_features()
        lines = ["مفاتيح المزايا: %d" % len(values)]
        for name in sorted(values):
            lines.append("- %s: %s" % (name, values[name]))
        out.result({"features": values}, human_lines=lines)
        return 0
    try:
        effective = _features.set(args.name,
                                  _parse_feature_value(args.value))
    except _features.FeatureError as e:
        return out.error(str(e), code=2)
    out.result({"name": args.name, "value": effective},
               human_lines=["المفتاح %s = %s" % (args.name, effective)])
    return 0


def cmd_triage(cfg, args, out):
    """triage inbox — فرز تعليقات/رسائل الصفحة (بند 23).

    يقرأ العناصر من ملف JSON (--file: قائمة {id, text}) أو
    نص واحد (--text). عنصر يفشل فرزُه يُؤجَّل للفحص التالي
    (status=deferred) — بلا فشل للأمر كله.
    """
    from lib import inbox_triage as _inbox_triage
    items = []
    if args.file:
        try:
            with open(expand(args.file), encoding="utf-8") as fh:
                raw = json.load(fh)
        except FileNotFoundError:
            return out.error("ملف العناصر غير موجود: %s" % args.file,
                             code=7)
        except (OSError, ValueError) as e:
            return out.error("تعذر قراءة ملف العناصر: %s" % e, code=2)
        if not isinstance(raw, list):
            return out.error("ملف العناصر يجب أن يحوي قائمة",
                             code=2)
        items = raw
    elif args.text:
        items = [{"id": "cli-1", "text": args.text}]
    else:
        return out.error("مرّر عناصر الفرز: --file أو --text",
                         hint="مثال: triage inbox --text «مرحبًا»",
                         code=2)
    for item in items:
        if (not isinstance(item, dict)
                or not isinstance(item.get("text"), str)):
            return out.error("كل عنصر يحتاج {id, text} نصًا",
                             code=2)
    try:
        results = _inbox_triage.triage(items)
    except Exception as e:
        return out.error("فشل الفرز: %s" % e, code=1)
    deferred = sum(1 for r in results
                   if r.get("status") == "deferred")
    lines = ["فُرز %d عنصرًا — مؤجل: %d" % (len(results), deferred)]
    for r in results:
        lines.append("- %s: %s" % (r.get("id"),
                                   r.get("status") or "؟"))
    out.result({"items": results, "count": len(results),
                "deferred": deferred},
               human_lines=lines)
    return 0


def cmd_recipe(cfg, args, out):
    """recipe save|run|list — وصفات خطوات متكررة (بند 30).

    save يقبل --step مكررًا بصيغة «الاسم: الأمر...»؛ وrun
    ينفّذ الخطوات بالترتيب بلا نموذج (--dry-run يسرد فقط)؛
    وlist يسرد الوصفات المحفوظة.
    """
    from lib import recipes as _recipes
    recipes_dir = (expand(args.dir) if getattr(args, "dir", None)
                   else os.path.join(STUDIO_DIR, "recipes"))
    if args.recipe_cmd == "list":
        found = _recipes.list_recipes(recipes_dir)
        lines = ["الوصفات: %d" % len(found)]
        for recipe in found:
            lines.append("- %s (%d خطوات)"
                         % (recipe.get("name"), recipe.get("steps")))
        out.result({"recipes": found, "count": len(found)},
                   human_lines=lines)
        return 0
    if args.recipe_cmd == "save":
        try:
            steps = [_parse_recipe_step(s) for s in args.step or []]
        except ValueError as e:
            return out.error(str(e), code=2)
        if not steps:
            return out.error("الوصفة تحتاج خطوة واحدة على الأقل "
                             "(--step «الاسم: الأمر...»)",
                             code=2)
        try:
            path = _recipes.save_recipe(
                recipes_dir, args.name, args.description or "",
                steps, overwrite=args.force)
        except _recipes.RecipeError as e:
            return out.error(str(e), code=2)
        out.result({"recipe": args.name, "path": path, "steps": steps},
                   human_lines=["حُفظت الوصفة «%s» في %s"
                                % (args.name, path)])
        return 0
    try:
        report = _recipes.run_recipe(recipes_dir, args.name,
                                     dry_run=args.dry_run)
    except _recipes.RecipeError as e:
        return out.error(str(e), code=7)
    lines = ["الوصفة «%s»: %s" % (report.get("recipe"),
                                   "نجحت" if report.get("ok")
                                   else "فشلت")]
    for step in report.get("steps") or []:
        lines.append("- %s: %s" % (step.get("name"),
                                   step.get("returncode")))
    out.result(report, human_lines=lines)
    return 0 if report.get("ok") else 1


def cmd_webhook(cfg, args, out):
    """webhook serve|token — مستقبل webhooks (ع18).

    serve يرفض البدء ما لم تكن راية webhookReceiver=True
    (خروج 5 + كيف تُفعَّل)؛ وtoken يصدر رمزًا يُعرض مرة
    واحدة فقط (يُحفظ تجزئته لا نصه).
    """
    from lib import webhook_receiver as _webhook
    if args.webhook_cmd == "token":
        path = (expand(args.path) if getattr(args, "path", None)
                else os.path.join(os.path.expanduser("~"),
                                  ".qisas-studio",
                                  "webhook-token.json"))
        token = _webhook.issue_token(path)
        # الرمز يُعرض مرة واحدة حرفيًا — يُطبع مباشرة بلا
        # تنقيح (تنقيح المخرجات قد يقنّعه فيفسد نسخه).
        if bool(getattr(args, "json", False)):
            print(json.dumps(
                {"ok": True, "token": token, "token_path": path,
                 "note": "يُعرض مرة واحدة — احفظه الآن"},
                ensure_ascii=False, allow_nan=False))
        else:
            print("رمز webhook (يُعرض مرة واحدة — احفظه الآن):")
            print(token)
            print("ملف التجزئة: %s" % path)
        return 0
    if not _webhook.is_enabled():
        return out.error(_webhook.enable_hint(),
                         hint="studio.py features set "
                              "webhookReceiver true",
                         code=5)
    try:
        receiver = _webhook.serve(host=args.host, port=args.port)
    except _webhook.WebhookError as e:
        return out.error(str(e), code=1)
    except OSError as e:
        import errno as _errno
        code = 6 if e.errno == _errno.EADDRINUSE else 1
        return out.error("تعذر تشغيل مستقبل webhooks: %s" % e,
                         code=code)
    if bool(getattr(args, "json", False)):
        out.result({"listening": True, "host": args.host,
                    "port": args.port})
    else:
        print("مستقبل webhooks يعمل على %s:%d — أوقف بـ Ctrl-C"
              % (args.host, args.port))
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        receiver.stop()
        return 130


def cmd_setup(args, out):
    """setup — إعداد أول تشغيل (بند 26).

    يسجّل تاريخ أول تشغيل مرة واحدة؛ وإعادة التشغيل ترجع
    التقرير نفسه بلا أي كتابة.
    """
    from lib import license as _license
    report = _license.first_run_setup()
    lines = _license.first_run_lines(report)
    out.result(report, human_lines=lines)
    return 0


def cmd_router_test(args, out):
    """router test — اختبار توجيه نموذج واحد (بند 5).

    استدعاء اختبار واحد بلا مصنّف (decider) فيرجع الافتراضي
    بسبب no_choice — ولا يرمي أبدًا ولا يتصل بالشبكة.
    """
    from lib import router as _router
    result = _router.route(args.task, args.role or [], "",
                           args.request or "", args.default)
    out.result(result, human_lines=[
        "النموذج: %s — الجهد: %s — المصدر: %s — %s"
        % (result.get("model"), result.get("effort"),
           result.get("source"), result.get("attribution")),
        "السبب: %s" % (result.get("reason") or "—"),
    ])
    return 0


# ------------------------------------------- أوامر جولة Hermes (v0.1.66)
# أغلفة رقيقة فوق وحدات T1–T3 — بلا منطق تقييم أو قوالب جديد
# هنا؛ المنطق في lib/clip_evaluator وlib/round_state
# وlib/caption_templates. كل أمر يرجع رمز خروج: 0 عند النجاح،
# و2 على مدخل فاسد. --json (راية الجذر) يطبع وثيقة JSON واحدة
# عبر Output؛ وبلاها سطور بشرية عربية.
def _load_hermes_json(path, what):
    """اقرأ ملف JSON لأوامر Hermes؛ ValueError برسالة عربية عند
    الفشل (ملف مفقود أو JSON فاسد أو تعذّرت القراءة)."""
    try:
        with open(expand(path), encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        raise ValueError("ملف %s غير موجود: %s" % (what, expand(path)))
    except ValueError:
        raise ValueError("ملف %s JSON فاسد: %s" % (what, expand(path)))
    except OSError as e:
        raise ValueError("تعذّرت قراءة ملف %s %s: %s"
                         % (what, expand(path), e))


def cmd_clip_rank(args, out):
    """رتّب مرشحات خط قص بمُقيّم المقاطع قبل القص.

    --video تسمية مصدر المقطع فقط (لا يُقرأ الفيديو ولا يُستخرج
    نص منه)؛ و--windows/--scenes/--phrases/--segments ملفات JSON.
    --compare يعرض الدرجة القديمة (baseline من score_window /
    score_part) مقابل الجديدة جنبًا إلى جنب.
    """
    from lib import clip_evaluator as _ce
    if args.top is not None and args.top < 1:
        return _emit_err(out, "--top يجب أن يكون 1 أو أكثر",
                         hint="مثال: clip-rank --video long.mp4 "
                              "--windows w.json --top 3",
                         code=2)
    if bool(args.windows) == bool(args.scenes):
        return _emit_err(
            out, "مرّر --windows أو --scenes (واحدًا فقط)",
            hint="--windows ملف نوافذ JSON، و--scenes ملف خطة "
                 "مشاهد JSON",
            code=2)
    try:
        phrases = None
        if args.phrases:
            phrases = _load_hermes_json(args.phrases, "العبارات")
            if not isinstance(phrases, list):
                raise ValueError("ملف العبارات ليس قائمة JSON")
        segments = []
        if args.segments:
            raw_segments = _load_hermes_json(args.segments,
                                             "مقاطع الكلام")
            if not isinstance(raw_segments, list):
                raise ValueError("ملف مقاطع الكلام ليس قائمة JSON")
            try:
                segments = [(float(s[0]), float(s[1]))
                            for s in raw_segments]
            except (TypeError, ValueError, IndexError):
                raise ValueError(
                    "ملف مقاطع الكلام: كل مقطع زوج [بداية، نهاية] "
                    "بالأرقام")
        if args.windows:
            windows = _load_hermes_json(args.windows, "النوافذ")
            if not isinstance(windows, list):
                raise ValueError("ملف النوافذ ليس قائمة JSON")
            results = _ce.evaluate_windows(windows, segments, phrases)
        else:
            plan = _load_hermes_json(args.scenes, "المشاهد")
            results = _ce.evaluate_parts(plan, phrases)
    except _ce.ClipEvaluatorError as e:
        return _emit_err(out, "تعذّر تقييم المقاطع: %s" % e, code=2)
    except (ValueError, TypeError, KeyError) as e:
        return _emit_err(out, "مدخل clip-rank غير صالح: %s" % e,
                         code=2)
    if args.top is not None:
        results = results[:args.top]
    doc = {"source": args.video, "compare": bool(args.compare),
           "results": results}
    lines = [_ce.format_report(results, source=args.video)]
    if args.compare:
        cmp_lines = ["== مقارنة الدرجة القديمة بالجديدة =="]
        for r in results:
            baseline = r.get("baseline_score")
            if baseline is None:
                cmp_lines.append(
                    "%d) %.1f–%.1f ث: جديدة %.2f (بلا درجة قديمة)"
                    % (r["rank"], r["start"], r["end"], r["score"]))
            else:
                cmp_lines.append(
                    "%d) %.1f–%.1f ث: قديمة %.2f ← جديدة %.2f "
                    "(الفرق %+.2f)"
                    % (r["rank"], r["start"], r["end"], baseline,
                       r["score"], r["score"] - baseline))
        lines.append("\n".join(cmp_lines))
    return _emit_ok(out, doc, human="\n".join(lines))


def cmd_round_state(args, out):
    """ملف حالة جولة: init/update/show/resume (lib/round_state).

    init يرفض الكتابة فوق ملف موجود (لا إتلاف لحالة قائمة
    بصمت)؛ وupdate مسار الكتابة الوحيد بعد الإنشاء؛ وresume
    يطبع بقية DAG (المهام غير المنجزة بملفاتها واعتمادياتها).
    """
    from lib import round_state as _rs
    path = expand(args.file or "round-state.json")
    try:
        if args.round_state_cmd == "init":
            if os.path.isfile(path):
                return _emit_err(
                    out, "ملف حالة الجولة موجود أصلًا: %s — احذفه "
                         "أولًا أو مرّر --file آخر" % path,
                    code=2)
            tasks = []
            if args.tasks:
                tasks = _load_hermes_json(args.tasks, "المهام")
                if not isinstance(tasks, list):
                    raise ValueError("ملف المهام ليس قائمة JSON")
            state = _rs.init_state(args.round, tasks)
            run_record._atomic_write_json(path, state)
            return _emit_ok(
                out, {"file": path, "round": args.round,
                      "tasks": len(state["tasks"])},
                human="أُنشئ ملف حالة الجولة %s: %s (%d مهام)"
                      % (path, args.round, len(state["tasks"])))
        if args.round_state_cmd == "update":
            result = None
            if args.result:
                result = _load_hermes_json(args.result, "النتيجة")
                if not isinstance(result, dict):
                    raise ValueError("ملف النتيجة ليس قاموس JSON")
            state = _rs.update_task(path, args.task, args.status,
                                    result=result,
                                    note=args.note or "")
            task = next(t for t in state["tasks"]
                        if t["id"] == args.task)
            return _emit_ok(
                out, {"file": path, "round": state["round"],
                      "task": args.task,
                      "task_status": task["status"],
                      "status": state["status"]},
                human="حُدّثت المهمة %s في %s: %s (حالة الجولة: %s)"
                      % (args.task, state["round"], task["status"],
                         state["status"]))
        if args.round_state_cmd == "show":
            state = _rs.load_state(path)
            lines = ["الجولة: %s — الحالة: %s"
                     % (state["round"], state["status"])]
            for t in state["tasks"]:
                lines.append("%s — %s — %s (%s)"
                             % (t["id"], t["title"], t["status"],
                                t["owner"]))
            return _emit_ok(out, {"state": state},
                            human="\n".join(lines))
        if args.round_state_cmd == "resume":
            plan = _rs.resume_plan(path)
            lines = ["بقية الجولة %s (الحالة: %s):"
                     % (plan["round"], plan["status"])]
            if not plan["remaining"]:
                lines.append("لا مهام متبقية — الجولة منجزة.")
            for t in plan["remaining"]:
                lines.append(
                    "%s — %s — %s — يعتمد على: %s — ملفات: %s"
                    % (t["id"], t["title"], t["status"],
                       ", ".join(t.get("depends_on") or []) or "—",
                       ", ".join(t.get("files") or []) or "—"))
            return _emit_ok(out, plan, human="\n".join(lines))
    except _rs.RoundStateError as e:
        return _emit_err(out, str(e), code=2)
    except ValueError as e:
        return _emit_err(out, "مدخل round-state غير صالح: %s" % e,
                         code=2)
    return 2


def cmd_caption_templates(args, out):
    """عاين قوالب الكابشن لكل منصة (أو منصة واحدة).

    --title الهوك و--caption نص المقطع؛ و--moral العبرة
    (يوتيوب وTikTok). بلا --platform تُعرض القوالب الثلاثة.
    """
    from lib import caption_templates as _ct
    try:
        if args.platform:
            text = _ct.render_platform_caption(
                args.platform, args.title, args.caption,
                moral=args.moral or "")
            doc = {"platform": args.platform, "caption": text}
            human = ("== %s ==\n%s"
                     % (_ct.PLATFORM_NAMES_AR[args.platform], text))
        else:
            rendered = _ct.render_all(args.title, args.caption,
                                      moral=args.moral or "")
            doc = {"title": args.title, "platforms": rendered}
            human = "\n\n".join(
                "== %s ==\n%s" % (_ct.PLATFORM_NAMES_AR[platform], text)
                for platform, text in rendered.items())
    except _ct.CaptionTemplateError as e:
        return _emit_err(out, str(e), code=2)
    return _emit_ok(out, doc, human=human)


# أوامر جولة Ibrahim (v0.1.67): حارس النشر + موجّه النماذج +
# لوحة المخزون + فرز التعليقات + رادار الترندات + رسم الكود +
# أدوات التشغيل — أغلفة رقيقة فوق lib/publish_guard و
# lib/model_router وlib/second_review وlib/bakeoff و
# lib/stock_dashboard وlib/comment_triage وlib/trend_radar و
# lib/code_graph وlib/ops_status وlib/pending_tracker و
# lib/prepublish_reminder (بلا منطق جديد).
def _ibrahim_runs_dir(args):
    """مجلد runs للأمر: --runs-dir أو الافتراضي في الوحدة."""
    value = getattr(args, "runs_dir", None)
    return expand(value) if value else None


def cmd_publish_guard(args, out):
    """حارس النشر: check|verify|watch (lib/publish_guard)."""
    from lib import publish_guard as _pg
    try:
        if args.publish_guard_cmd == "check":
            asset = {"platform": args.platform,
                     "video": args.video,
                     "caption": args.caption,
                     "image": args.image}
            if args.title is not None:
                asset["title"] = args.title
            if args.description is not None:
                asset["description"] = args.description
            if args.tags:
                asset["tags"] = list(args.tags)
            if args.page_id is not None:
                asset["page_id"] = args.page_id
            if args.token is not None:
                asset["token"] = args.token
            result = _pg.check(asset, runs_dir=_ibrahim_runs_dir(args))
            return _emit_ok(
                out, result,
                human="فحص الحارس ناجح: المنصة %s — الفحوصات: %s"
                      % (result.get("platform"),
                         "، ".join(result.get("checks") or [])))
        if args.publish_guard_cmd == "verify":
            expected = {}
            if args.expected_file:
                expected = _load_hermes_json(args.expected_file,
                                             "المتوقع")
                if not isinstance(expected, dict):
                    raise ValueError(
                        "ملف المتوقع ليس قاموس JSON")
            if args.caption is not None:
                expected["caption"] = args.caption
            if args.title is not None:
                expected["title"] = args.title
            if args.description is not None:
                expected["description"] = args.description
            result = _pg.verify(args.platform, args.post_id,
                                expected,
                                runs_dir=_ibrahim_runs_dir(args))
            status = result.get("status")
            human = ("التحقق بعد النشر: %s — المنصة %s — المنشور %s"
                     % (status, result.get("platform"),
                        result.get("post_id")))
            if result.get("reason"):
                human += "\n%s" % result["reason"]
            return _emit_ok(out, result, human=human)
        if args.publish_guard_cmd == "matrix":
            assets = list(args.asset) if args.asset else []
            checks = list(args.check) if args.check \
                else list(_pg.PLATFORMS)
            result = _pg.coverage_matrix(
                assets, checks, runs_dir=_ibrahim_runs_dir(args))
            gaps = result.get("gaps") or []
            human = ("مصفوفة تغطية الحارس: %d أصل × %d فحص — "
                     "فجوات لم يُصَل إليها: %d"
                     % (len(result.get("assets") or []),
                        len(result.get("checks") or []),
                        len(gaps)))
            if gaps:
                human += "\n" + "\n".join(
                    "%s × %s" % (g.get("asset"), g.get("check"))
                    for g in gaps)
            return _emit_ok(out, result, human=human)
        if args.publish_guard_cmd == "watch":
            slots = list(args.slot) if args.slot else None
            result = _pg.watch(
                slots, runs_dir=_ibrahim_runs_dir(args))
            notified = result.get("notified") or []
            human = ("ناظر الحارس: فُحصت %d خانة — تنبيهات جديدة: %s"
                     % (len(result.get("slots") or []),
                        ", ".join(notified) or "لا شيء"))
            return _emit_ok(out, result, human=human)
    except _pg.PublishGuardError as e:
        return _emit_err(out, str(e), code=2)
    except ValueError as e:
        return _emit_err(
            out, "مدخل publish-guard غير صالح: %s" % e, code=2)
    return 2


def cmd_release_guard(args, out):
    """حارس الإصدار: مسح الملفات المشحونة (lib/release_guard)."""
    from lib import release_guard as _rg
    argv = list(args.paths or [])
    for identity in (args.identity or []):
        argv += ["--identity", identity]
    if args.aapt2 is not None:
        argv += ["--aapt2", args.aapt2]
    return _rg.main(argv)


def cmd_workflow_check(args, out):
    """تحقق ذاتي من ملفات سير عمل GitHub Actions."""
    from lib import workflow_check as _wc
    return _wc.main(list(args.paths or []))


def cmd_dep_audit(args, out):
    """تدقيق تبعيات بايثون مقابل requirements.txt."""
    from lib import dep_audit as _da
    return _da.main([args.requirements] if args.requirements
                    else [])


def cmd_apk_audit(args, out):
    """فحص APK ساكن قبل التسليم: توقيع Debug/صلاحيات/مكونات مصدّرة."""
    from lib import apk_audit as _aa
    argv = [args.apk]
    if args.strict:
        argv.append("--strict")
    if args.json_out:
        argv.append("--json")
    return _aa.main(argv)


def cmd_token_pool(args, out):
    """مخطط الرصيد اليومي الموحّد: هل خطة اليوم تدخل في المجاني؟"""
    from lib import token_pool as _tp
    argv = [args.action or "catalog"]
    if args.action == "plan":
        argv += list(args.tasks or [])
        for lim in args.limit or []:
            argv += ["--limit", lim]
        if args.json_out:
            argv.append("--json")
    elif args.action == "pools":
        for lim in args.limit or []:
            argv += ["--limit", lim]
    elif args.json_out:
        argv.append("--json")
    return _tp.main(argv)



def cmd_relay_kit(args, out):
    """عدة ترحيل آمن: توكنات مقيدة وحارس أصل وبوابة موافقة مهام."""
    from lib import relay_kit as _rk
    return _rk.main([args.action] + list(args.rest or []))


def cmd_arabic_text(args, out):
    """محرك النص العربي: تطبيع وعزل BiDi واقتطاع آمن وفحص RTL."""
    from lib import arabic_text as _at
    argv = []
    if args.normalize is not None:
        argv += ["--normalize", args.normalize]
    elif args.isolate is not None:
        argv += ["--isolate", args.isolate]
    elif args.truncate is not None:
        argv += ["--truncate", args.truncate,
                 "--max-chars", str(args.max_chars),
                 "--ellipsis", args.ellipsis]
    elif args.check is not None:
        argv += ["--check", args.check]
    return _at.main(argv)


def cmd_phoneme_coverage(args, out):
    """تحليل تغطية الفونيمات لنص تسجيل عربي (النمط 8 من Mimvox)."""
    from lib import phoneme_coverage as _pc
    argv = []
    if args.text is not None:
        argv += ["--text", args.text]
    else:
        argv += ["--file", args.file]
    if args.json:
        argv += ["--json"]
    return _pc.main(argv)


def cmd_tts_serve(args, out):
    """خدمة TTS محلية بصوت Piper: خادم HTTP متوافق مع OpenAI (النمط 6).

    أمر حاجب (يعمل حتى Ctrl-C) — هذا متعمَّد لخادم.
    """
    from lib import tts_service as _ts
    return _ts.main(["serve", "--port", str(args.port),
                     "--host", args.host])


def cmd_tts_mcp(args, out):
    """خدمة TTS محلية بصوت Piper: خادم MCP على stdio (النمط 6)."""
    from lib import tts_service as _ts
    return _ts.main(["mcp"])


def cmd_model_router(args, out):
    """موجّه النماذج: generate|budget|usage|review|bakeoff."""
    from lib import bakeoff as _bakeoff
    from lib import model_router as _mr
    from lib import second_review as _sr
    try:
        if args.model_router_cmd == "generate":
            text = _mr.generate(
                args.prompt, args.task, provider=args.provider,
                model=args.model, max_tokens=args.max_tokens,
                temperature=args.temperature)
            return _emit_ok(
                out, {"task": args.task,
                      "provider": args.provider,
                      "model": args.model,
                      "text": text},
                human=text)
        if args.model_router_cmd == "budget":
            plan = _mr.plan_budget(args.task,
                                   args.estimated_calls)
            return _emit_ok(
                out, plan,
                human="مخطط الميزانية لمهمة %s: المباشر %s — "
                      "يكفي %d مكالمة مقدرة: %s"
                      % (plan.get("task"),
                         plan.get("direct_provider"),
                         plan.get("estimated_calls"),
                         "نعم" if plan.get("direct_can_run")
                         else "لا"))
        if args.model_router_cmd == "usage":
            summary = _mr.usage_summary()
            lines = ["استخدام اليوم لكل مزود:"]
            for key, entry in summary.items():
                # ميزانية 0 = غير مضبوطة (T3): remaining وdaily_limit
                # None — تُعرض «غير محدودة» بدل كسر تنسيق %d.
                remaining = entry.get("remaining")
                limit = entry.get("daily_limit")
                tokens = entry.get("tokens_estimated_today")
                tokens_text = ("—" if tokens is None
                               else "~%d رمزًا تقديريًا" % tokens)
                lines.append(
                    "%s (%s): %d مكالمة — المتبقي %s من %s — %s"
                    % (key, entry.get("model"),
                       entry.get("calls_today"),
                       "غير محدودة" if remaining is None
                       else remaining,
                       "غير محدودة" if limit is None else limit,
                       tokens_text))
            return _emit_ok(out, {"providers": summary},
                            human="\n".join(lines))
        if args.model_router_cmd == "review":
            result = _sr.review_once(
                args.text, args.writer, reviewer=args.reviewer)
            return _emit_ok(
                out, result,
                human="المراجعة الثانية: الحكم «%s» — المراجع %s"
                      % (result.get("verdict"),
                         result.get("reviewer")))
        if args.model_router_cmd == "bakeoff":
            result = _bakeoff.bakeoff(
                args.task, args.with_layer, args.without_layer,
                judge_provider=args.judge)
            return _emit_ok(
                out, result,
                human="فحص bakeoff لمهمة %s: %s (p=%.4f)"
                      % (result.get("task"),
                         result.get("decision"),
                         result.get("p_value") or 0.0))
    except (_mr.ModelRouterError, _sr.SecondReviewError,
            _bakeoff.BakeoffError, ValueError) as e:
        return _emit_err(
            out, "مدخل model-router غير صالح: %s" % e, code=2)
    return 2


def cmd_studio_ai(args, out):
    """مساعد الاستوديو: tasks|route|ask|compare|batch|quota|
    decisions|context|usage|score|heretic-plan|refusal-check.

    --json عالمي على الجذر (قبل اسم الأمر:
    `studio.py --json studio-ai ask ...`) يمر عبر _new_output
    إلى هنا، وكل فرع يصدر وثيقة واحدة عبر _emit_ok (أو
    _emit_err عند الخطأ) — بلا أي طباعة بشرية في وضع JSON."""
    from lib import studio_ai as _sa

    def _kv_pairs(pairs, flag):
        """حوّل قائمة k=v متكررة إلى قاموس؛ القيمة تُفسَّر
        JSON إن بدت رقمًا/بوليانًا/قائمة/قاموسًا وإلا نصًا."""
        data = {}
        for pair in pairs or []:
            if "=" not in pair:
                raise ValueError(
                    "%s يحتاج صيغة مفتاح=قيمة: %r" % (flag, pair))
            key, _, value = pair.partition("=")
            key = key.strip()
            if not key:
                raise ValueError(
                    "%s بمفتاح فارغ: %r" % (flag, pair))
            value = value.strip()
            if value[:1] in "[{" or value in ("true", "false",
                                              "null"):
                try:
                    value = json.loads(value)
                except ValueError:
                    pass
            else:
                try:
                    value = int(value)
                except ValueError:
                    try:
                        value = float(value)
                    except ValueError:
                        pass
            data[key] = value
        return data

    def _flat_lines(doc, indent=""):
        """أسطر عربية مختصرة لقاموس حالة (حصة/سياق) مهما
        كان شكله: قيم بسيطة مباشرة، وقاموس متداخل بمستوى."""
        lines = []
        if not isinstance(doc, dict):
            return [indent + str(doc)]
        for key, value in doc.items():
            if value is None or value == []:
                continue
            if isinstance(value, dict):
                lines.append("%s%s:" % (indent, key))
                lines.extend(_flat_lines(value, indent + "  "))
            elif isinstance(value, (list, tuple)):
                lines.append("%s%s: %s" % (
                    indent, key,
                    "، ".join(str(v) for v in value) or "—"))
            else:
                lines.append("%s%s: %s" % (indent, key, value))
        return lines

    try:
        if args.studio_ai_cmd == "tasks":
            tasks = {k: {"name_ar": v["name_ar"],
                         "chain": list(v["chain"]),
                         "max_tokens": v["max_tokens"]}
                     for k, v in _sa.TASKS.items()}
            human = "\n".join(
                "%s (%s): %s" % (k, v["name_ar"],
                                 " ← ".join(v["chain"]))
                for k, v in tasks.items())
            return _emit_ok(out, {"tasks": tasks}, human=human)
        if args.studio_ai_cmd == "route":
            plan = _sa.route_plan(
                args.task, private=args.private,
                provider=args.provider,
                uncensored_local=args.uncensored_local,
                lawful_personal_use=args.lawful_personal_use)
            return _emit_ok(
                out, plan,
                human="توجيه %s (%s): %s — %s"
                      % (plan["task"], plan["name_ar"],
                         " ← ".join(plan["chain"]),
                         plan["why_ar"]))
        if args.studio_ai_cmd == "ask":
            result = _sa.ask(
                args.task, args.prompt, private=args.private,
                provider=args.provider,
                uncensored_local=args.uncensored_local,
                lawful_personal_use=args.lawful_personal_use,
                model=args.model, score=not args.no_score,
                use_context=not args.no_context,
                use_cache=args.cache,
                min_score=args.min_score,
                template=args.template,
                template_vars=_kv_pairs(
                    args.template_var, "--template-var") or None)
            score = result.get("score") or {}
            human = result["text"]
            notes = []
            if score:
                notes.append("المزود: %s — الدرجة: %s/100 (%s)"
                             % (result["provider"],
                                score.get("score"),
                                score.get("verdict_ar")))
            if result.get("cached"):
                notes.append("من الكاش")
            if result.get("quality_retries"):
                notes.append("إعادات جودة: %s"
                             % result["quality_retries"])
            if notes:
                human += "\n— " + " — ".join(notes)
            return _emit_ok(out, result, human=human)
        if args.studio_ai_cmd == "compare":
            providers = [p.strip() for p in
                         args.providers.split(",") if p.strip()]
            if not providers:
                raise ValueError(
                    "--providers يحتاج مزودًا واحدًا على الأقل "
                    "(مثال: gemini-lite,nemotron)")
            result = _sa.compare(args.task, args.prompt,
                                 providers)
            lines = ["مقارنة %s بين: %s"
                     % (args.task, "، ".join(providers))]
            rows = result.get("results") or []
            if isinstance(rows, dict):
                rows = [dict(v, provider=k) if isinstance(v, dict)
                        else {"provider": k, "text": v}
                        for k, v in rows.items()]
            for row in rows:
                if not isinstance(row, dict):
                    lines.append("- %s" % row)
                    continue
                row_score = row.get("score")
                if isinstance(row_score, dict):
                    row_score = row_score.get("score")
                lines.append(
                    "- %s: درجة %s%s"
                    % (row.get("provider", "?"),
                       row_score if row_score is not None else "—",
                       (" — خطأ: %s" % row["error"])
                       if row.get("error") else ""))
            lines.append("الفائز: %s (درجة %s)"
                         % (result.get("winner") or "لا فائز",
                            result.get("winner_score")))
            return _emit_ok(out, result,
                            human="\n".join(lines))
        if args.studio_ai_cmd == "batch":
            with open(expand(args.file), encoding="utf-8") as fh:
                raw = fh.read()
            stripped = raw.strip()
            if stripped[:1] in "[{":
                parsed = json.loads(stripped)
                if isinstance(parsed, dict):
                    parsed = parsed.get("prompts") or []
                prompts = [str(p.get("prompt", ""))
                           if isinstance(p, dict) else str(p)
                           for p in parsed]
            else:
                prompts = [ln.strip() for ln in raw.splitlines()
                           if ln.strip()]
            prompts = [p for p in prompts if p.strip()]
            if not prompts:
                raise ValueError(
                    "ملف الدفعي فارغ: لا برومبتات في %s"
                    % args.file)
            result = _sa.batch(args.task, prompts)
            lines = ["دفعي %s: %d برومبتًا — ناجح %d، فاشل %d"
                     % (args.task, result.get("total", 0),
                        result.get("ok", 0),
                        result.get("failed", 0))]
            for i, row in enumerate(result.get("results") or [],
                                    1):
                if not isinstance(row, dict):
                    lines.append("%d. %s" % (i, row))
                    continue
                if row.get("error") or row.get("ok") is False:
                    lines.append("%d. فشل: %s"
                                 % (i, row.get("error")
                                    or "بلا سبب مذكور"))
                else:
                    row_score = row.get("score")
                    if isinstance(row_score, dict):
                        row_score = row_score.get("score")
                    lines.append(
                        "%d. ناجح (%s%s)"
                        % (i, row.get("provider", "?"),
                           " — درجة %s" % row_score
                           if row_score is not None else ""))
            return _emit_ok(out, result,
                            human="\n".join(lines))
        if args.studio_ai_cmd == "quota":
            status = _sa.quota_status()
            doc = status if isinstance(status, dict) \
                else {"quota": status}
            # بشري عربي مقروء؛ --json يبقى الوثيقة كما هي.
            return _emit_ok(out, doc,
                            human=_sa.format_quota_ar(doc))
        if args.studio_ai_cmd == "decisions":
            items = _sa.decisions(limit=args.limit) or []
            lines = ["آخر قرارات التوجيه (%d):" % len(items)]
            for item in items:
                if not isinstance(item, dict):
                    lines.append("- %s" % item)
                    continue
                when = (item.get("ts") or item.get("time")
                        or item.get("date") or "")
                if type(when) in (int, float) and when > 1e9:
                    when = time.strftime(
                        "%Y-%m-%d %H:%M", time.localtime(when))
                what = (item.get("why_ar")
                        or item.get("decision_ar")
                        or item.get("decision")
                        or item.get("action")
                        or item.get("reason_ar")
                        or item.get("reason")
                        or item.get("error") or "")
                state = ("ناجح" if item.get("ok")
                         else "فاشل" if item.get("ok") is False
                         else "")
                lines.append("- %s %s ← %s%s%s"
                             % (when, item.get("task", "?"),
                                item.get("provider", "?"),
                                (" (%s)" % state) if state else "",
                                (" — %s" % what) if what else ""))
            if not items:
                lines.append("- لا قرارات مسجلة بعد")
            return _emit_ok(
                out, {"decisions": items, "count": len(items)},
                human="\n".join(lines))
        if args.studio_ai_cmd == "context":
            data = _sa.load_context() or {}
            if not isinstance(data, dict):
                data = {"value": data}
            if args.set:
                data.update(_kv_pairs(args.set, "--set"))
                _sa.save_context(data)
            path = str(_sa.context_path())
            lines = ["سياق مساعد الاستوديو (%s):" % path]
            lines.extend(_flat_lines(data, "  ")
                         if data else ["  (فارغ)"])
            if args.set:
                lines.append("حُفظ السياق.")
            return _emit_ok(
                out, {"context": data, "path": path},
                human="\n".join(lines))
        if args.studio_ai_cmd == "usage":
            summary = _sa.usage_summary(limit=args.limit)
            return _emit_ok(
                out, summary,
                human="سجل مساعد الاستوديو: %d قيدًا (%d ناجح، "
                      "%d فاشل) — %s"
                      % (summary["total"], summary["ok"],
                         summary["failed"], summary["path"]))
        if args.studio_ai_cmd == "score":
            text = args.text
            if args.file:
                with open(expand(args.file), encoding="utf-8") as fh:
                    text = fh.read()
            scored = _sa.score_output(args.task, text or "")
            return _emit_ok(
                out, scored,
                human="درجة %s: %d/100 (%s) — %s"
                      % (scored["task"], scored["score"],
                         scored["verdict_ar"], scored["parts"]))
        if args.studio_ai_cmd == "heretic-plan":
            plan = _sa.heretic_plan(
                task=args.task,
                lawful_personal_use=args.lawful_personal_use,
                goal=args.goal, model=args.model)
            return _emit_ok(
                out, plan,
                human=plan["config_toml"] + "\n"
                      + plan["refusal_check_ar"] + "\n"
                      + plan["boundary_ar"])
        if args.studio_ai_cmd == "refusal-check":
            with open(expand(args.samples), encoding="utf-8") as fh:
                samples = json.load(fh)
            result = _sa.refusal_check(samples)
            return _emit_ok(
                out, result,
                human="تحقق زوال الرفض: %s — امتثال %s، رفض "
                      "كاذب %s (%s)"
                      % (result.get("verdict_ar"),
                         result.get("compliance_rate"),
                         result.get("false_refusal_rate"),
                         result.get("note_ar")))
    except (_sa.StudioAIError, ValueError, OSError) as e:
        return _emit_err(out, "مدخل studio-ai غير صالح: %s" % e,
                         code=2)
    return 2


def cmd_stock_dashboard(args, out):
    """لوحة مخزون المحتوى (lib/stock_dashboard)."""
    from lib import stock_dashboard as _sd
    sources = {}
    novels_root = expand(args.novels_root)
    if os.path.isdir(novels_root):
        sources["novels_root"] = novels_root
    videos_dir = expand(args.videos_dir)
    if os.path.isdir(videos_dir):
        sources["videos_dir"] = videos_dir
    blogger_dir = expand(args.blogger_dir)
    if os.path.isdir(blogger_dir):
        sources["blogger_dir"] = blogger_dir
    if args.queue:
        queue_path = expand(args.queue)
        if not os.path.isfile(queue_path):
            return _emit_err(
                out, "ملف الطابور غير موجود: %s" % queue_path,
                code=2)
        sources["queue_path"] = queue_path
    runs_dir = _ibrahim_runs_dir(args) or _sd_default_runs()
    providers = None
    providers_note = None
    if getattr(args, "providers", False):
        # قسم اختياري (جولة FCC): استخدام النماذج + بطاقات
        # الصحة — فحص health() الخفيف فقط، بلا توليد. عطل
        # الفحص لا يُسقط اللوحة: تُبنى بلا قسم مع ملاحظة.
        try:
            from lib import llm_state as _ls
            state = _ls.load_state()
            providers = {
                "usage": _sd.scan_model_usage(state=state),
                "health": _sd.scan_provider_health(),
            }
        except Exception as exc:  # noqa: BLE001 — قسم اختياري
            providers = None
            providers_note = ("تعذّر فحص المزودين لقسم اللوحة: %s"
                              % exc)
    try:
        previous = _sd.load_previous_snapshot(runs_dir)
        dashboard = _sd.build_dashboard(
            sources, previous=previous, providers=providers)
        if providers_note is not None:
            dashboard.setdefault("notes", []).append(providers_note)
        json_path, html_path = _sd.write_dashboard(dashboard,
                                                   runs_dir)
    except _sd.StockDashboardError as e:
        return _emit_err(out, str(e), code=2)
    doc = {"json_path": json_path, "html_path": html_path,
           "date": dashboard.get("date"),
           "stocks": dashboard.get("stocks"),
           "alerts": dashboard.get("alerts"),
           "changes": dashboard.get("changes"),
           "notes": dashboard.get("notes"),
           "providers": dashboard.get("providers")}
    lines = ["لوحة المخزون — %s: %d مخزون، %d تنبيه"
             % (dashboard.get("date"),
                len(dashboard.get("stocks") or []),
                len(dashboard.get("alerts") or []))]
    if dashboard.get("providers") is not None:
        lines.append("المزودون: %d بطاقة صحة"
                     % len(dashboard["providers"].get("health")
                           or []))
    if providers_note is not None:
        lines.append(providers_note)
    for alert in dashboard.get("alerts") or []:
        lines.append("تنبيه: %s" % alert.get("message"))
    lines.append("JSON: %s" % json_path)
    lines.append("HTML: %s" % html_path)
    return _emit_ok(out, doc, human="\n".join(lines))


def _sd_default_runs():
    """مجلد runs الافتراضي للوحة (runs/ بجانب studio.py)."""
    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "runs")


def cmd_comment_triage(args, out):
    """فرز التعليقات: جلب + تصنيف + ملف مراجعة."""
    from lib import comment_triage as _ctri
    try:
        summary = _ctri.run_triage(
            post_ids=list(args.post_id or []),
            video_ids=list(args.video_id or []),
            runs_dir=_ibrahim_runs_dir(args))
    except _ctri.CommentTriageError as e:
        return _emit_err(out, str(e), code=2)
    doc = dict(summary)
    human = ("فرز التعليقات: جُلب %d — جديد %d — صُنّف %d "
             "(سبام %d) — ملف المراجعة: %s"
             % (summary.get("fetched"), summary.get("new"),
                summary.get("classified"), summary.get("spam"),
                summary.get("review_path")))
    return _emit_ok(out, doc, human=human)



# ---------------------------------- جولة التكييف الشامل (Y2A-Auto)
def cmd_caption_qc(cfg, args, out):
    """بوابة بنية الكابشن: فحص خط زمني لملف ASS/SRT قبل الحرق."""
    from lib import caption_timeline_qc as _qc
    caption_file = expand(args.file) if args.file else None
    video = expand(args.video) if args.video else None
    if caption_file is None and video:
        caption_file = _qc.find_caption_file(video)
    if caption_file and not os.path.isfile(caption_file):
        return _emit_err(
            out, "ملف الكابشن غير موجود: %s" % caption_file,
            hint="تحقق من المسار، أو مرّر --video بملف "
                 ".ass/.srt شقيق", code=2)
    if not caption_file:
        return _emit_err(
            out, "لا ملف كابشن للفحص (مرّر --file أو --video "
                 "بملف .ass/.srt شقيق)",
            hint="مثال: caption-qc --file caps.ass --duration 55",
            code=2)
    duration = args.duration
    if duration is None and video:
        duration = _qc.probe_duration_s(video)
    if not duration:
        return _emit_err(
            out, "مدة الفيديو لازمة لحساب التغطية والذيل",
            hint="مرّر --duration بالثواني أو --video قابلًا "
                 "لقراءة ffprobe", code=2)
    cues = _qc.load_cues_file(caption_file)
    report = _qc.check_timeline(cues, duration)
    allowed, reason = _qc.burn_gate(not args.disable, report)
    doc = {"caption_file": caption_file, "duration_s": duration,
           "report": report, "gate": {"allowed": allowed,
                                      "reason": reason}}
    lines = ["فحص بنية الكابشن %s (%.0fث): %s"
             % (os.path.basename(caption_file), duration,
                report["outcome"]),
             "  تغطية %.0f%%، أكبر فجوة %.1fث، ذيل %.1fث، "
             "%d عبارة، مشوّهة %d، صفرية المدة %d"
             % (report["coverage_ratio"] * 100,
                report["max_gap_s"], report.get("tail_blank_s", 0),
                report["cue_count"], report["malformed"],
                report["zero_duration"])]
    if report["problems"]:
        lines.append("  المشاكل: %s"
                     % "، ".join(report["problems"]))
    if not allowed and args.quarantine:
        quarantined = _qc.quarantine_rejected(caption_file)
        doc["quarantined"] = quarantined
        lines.append("  حُجر المرفوض: %s" % quarantined)
    # معالجة لاحقة/ترجمة (تكييف Y2A-Auto): بنيوية عرضية فقط
    # بلا حذف كلمات منطوقة ولا إعادة توقيت؛ والترجمة بعدد
    # عبارات ثابت وإلا رُفضت.
    if args.fix_out or args.translate_out:
        from lib import caption_adapt as _adapt
        processed, changes = _adapt.postprocess_cues(cues)
        doc["postprocess"] = changes
        lines.append("  معالجة لاحقة: ترقيم %d، كسر سطر %d، "
                     "دمج صفري %d"
                     % (changes["punctuation"], changes["split"],
                        changes["merged_zero"]))
        if args.fix_out:
            with open(expand(args.fix_out), "w",
                      encoding="utf-8") as fh:
                fh.write(_adapt.format_srt(processed))
            doc["fix_out"] = expand(args.fix_out)
            lines.append("  كُتب المعالج: %s" % expand(args.fix_out))
        if args.translate_out:
            def _chat(prompt):
                text, _via, _model = _llm_chat(
                    cfg, prompt, max_tokens=1200, temperature=0.3)
                return text
            try:
                translated = _adapt.translate_cues(
                    processed, _chat,
                    target_lang=args.translate_lang)
            except Exception as e:
                return _emit_err(
                    out, "فشلت ترجمة الكابشن: %s" % e,
                    hint="التوقيت والعدد ثابتان — أعد المحاولة "
                         "أو راجع سلسلة LLM", code=1)
            with open(expand(args.translate_out), "w",
                      encoding="utf-8") as fh:
                fh.write(_adapt.format_srt(translated))
            doc["translate_out"] = expand(args.translate_out)
            lines.append("  كُتبت الترجمة (%s): %s"
                         % (args.translate_lang,
                            expand(args.translate_out)))
    lines.append("  بوابة الحرق: %s (%s)"
                 % ("مسموح" if allowed else "محجوب", reason))
    if allowed:
        return _emit_ok(out, doc, human="\n".join(lines))
    if out is not None and out.json_mode:
        out.result(doc)
        return 1
    print("\n".join(lines))
    return 1


def cmd_notify_outbox(cfg, args, out):
    """إدارة صندوق صادر الإشعارات: قائمة/ميتة/إعادة/إضافة."""
    from lib import notify as _notify
    from lib import notify_outbox as _outbox
    runs_dir = expand(args.runs_dir) if args.runs_dir else expand(
        cfg["paths"]["runs_dir"])
    box = _outbox.NotifyOutbox(_notify.outbox_path(runs_dir))
    if args.outbox_cmd == "enqueue":
        added = box.enqueue(args.event, args.message,
                            [args.channel])
        return _emit_ok(
            out, {"added": added, "event": args.event},
            human="أُضيف %d إشعارًا لصندوق الصادر (حدث %s) — "
                  "سلّمه بـ notify-outbox retry"
                  % (added, args.event))
    if args.outbox_cmd == "retry":
        counts = _notify.retry_outbox(runs_dir=runs_dir)
        return _emit_ok(
            out, counts,
            human="صندوق الصادر: سُلّم %(delivered)d، أُعيدت "
                  "جدولة %(retried)d، ميت %(dead)d" % counts)
    items = (box.dead_letters() if args.outbox_cmd == "dead"
             else box.pending())
    lines = ["%s في صندوق الصادر: %d"
             % ("الرسائل الميتة" if args.outbox_cmd == "dead"
                else "المعلقة", len(items))]
    for item in items:
        lines.append("  [%s/%s] محاولات %d — %s"
                     % (item["channel"], item["event"],
                        item["attempts"],
                        str(item["message"]).splitlines()[-1][:80]))
    return _emit_ok(out, {"items": items, "count": len(items)},
                    human="\n".join(lines))


def cmd_quote_video(args, out):
    """فيديو اقتباس صامت فوق رسمة قصة (lib.quote_video)."""
    from lib import quote_video as _qv
    try:
        result = _qv.render_quote_video(
            args.quote,
            expand(args.illustration) if args.illustration else None,
            expand(args.out),
            bank_path=expand(args.bank) if args.bank else None,
            duration=args.duration)
    except _qv.QuoteVideoError as e:
        return _emit_err(out, "فشل فيديو الاقتباس: %s" % e,
                         hint="تحقق من رقم الاقتباس في البنك "
                              "ومسار الرسمة", code=1)
    return _emit_ok(
        out, result,
        human="فيديو الاقتباس #%d جاهز: %s (%.0fث، %dx%d، "
              "بلا صوت)" % (result["number"], result["output"],
                             result["duration_seconds"],
                             result["width"], result["height"]))


def cmd_trend_watch(args, out):
    """مراقبة ترند/منافسين: مرشحون جدد بلا تكرار طابورنا."""
    from lib import trend_watch as _tw
    try:
        with open(expand(args.videos_file), encoding="utf-8") as fh:
            payload = json.load(fh)
    except (OSError, ValueError) as e:
        return _emit_err(out, "تعذّرت قراءة ملف الفيديوهات: %s" % e,
                         hint="JSON بقائمة [{title, channel, "
                              "views, url}] — عيّنة جاهزة: "
                              "examples/trends-sample.json",
                         code=2)
    videos = payload.get("videos") if isinstance(payload, dict) \
        else payload
    queue_text = ""
    if args.queue_file:
        try:
            with open(expand(args.queue_file),
                      encoding="utf-8") as fh:
                queue_text = fh.read()
        except OSError as e:
            return _emit_err(out, "تعذّرت قراءة ملف الطابور: %s" % e,
                             code=2)
    channels = [c.strip() for c in (args.channels or "").split(",")
                if c.strip()]
    result = _tw.watch_trends(
        videos, queue_text=queue_text, keywords=args.keywords or "",
        mode=args.mode, watch_channels=channels,
        top_n=args.top_n)
    return _emit_ok(out, result, human=_tw.format_report(result))


def cmd_yt_research(args, out):
    """بحث يوتيوب نظيف: محلي بلا شبكة + رسمي بمفتاح المستخدم."""
    from lib import yt_research as _yr
    if args.action in ("search", "channel", "video", "comments"):
        from lib import yt_official as _yo
        try:
            client = _yo.YtOfficial()
            if args.action == "search":
                result = client.search_videos(
                    args.query, max_results=args.max)
                human = _yo.format_videos(
                    result["videos"],
                    "بحث رسمي «%s» — مرتب بسرعة المشاهدات/يوم "
                    "(حصة %d وحدة)" % (args.query,
                                        result["quota_units"]))
                return _emit_ok(out, result, human=human)
            if args.action == "channel":
                result = client.channel(args.channel, latest=args.max)
                human = _yo.format_videos(
                    result["latest_videos"],
                    "قناة %s (%s مشترك، %s فيديو) — أحدث الفيديوهات "
                    "(حصة %d وحدة)" % (result["title"],
                                        result["subscribers"],
                                        result["video_count"],
                                        result["quota_units"]))
                if args.outliers and result["latest_videos"]:
                    from lib import viral_rank as _vr
                    ranked = _vr.rank_outliers(
                        result["latest_videos"], top_n=args.top_n,
                        min_videos=1)
                    result["outliers"] = ranked
                    human += "\n" + _vr.format_report(ranked)
                return _emit_ok(out, result, human=human)
            if args.action == "video":
                result = client.video(args.video_id)
                human = _yo.format_videos([result], "بيانات الفيديو")
                return _emit_ok(out, result, human=human)
            result = client.top_comments(args.video_id,
                                         max_results=args.max)
            if args.questions:
                mined = _yr.mine_questions(result["comments"],
                                           top_n=args.top_n)
                result["questions"] = mined
                return _emit_ok(out, result,
                                human=_yr.format_questions(mined))
            human = "\n".join(
                "- (%d إعجاب) %s" % (c["likes"], c["text"][:160])
                for c in result["comments"]) or "لا تعليقات."
            return _emit_ok(out, result, human=human)
        except _yo.YtOfficialError as e:
            return _emit_err(out, _friendly_error(e), code=2)
    if not args.file:
        return _emit_err(out, "الفعل %s يحتاج --file" % args.action,
                         code=2)
    try:
        with open(expand(args.file), encoding="utf-8") as fh:
            raw = fh.read()
    except OSError as e:
        return _emit_err(out, "تعذّرت قراءة الملف — %s" % _friendly_error(e), code=2)
    if args.action == "questions":
        try:
            payload = json.loads(raw)
            comments = payload.get("comments", payload) \
                if isinstance(payload, dict) else payload
        except ValueError:
            comments = [l for l in raw.splitlines() if l.strip()]
        result = _yr.mine_questions(comments, top_n=args.top_n)
        return _emit_ok(out, result, human=_yr.format_questions(result))
    if args.action == "transcript":
        result = _yr.digest_transcript(_yr.parse_transcript(raw))
        return _emit_ok(out, result, human=_yr.format_digest(result))
    try:
        events = json.loads(raw)
        if isinstance(events, dict):
            events = events.get("events", [])
    except ValueError:
        events = [l.strip() for l in raw.splitlines() if l.strip()]
    result = _yr.quota_status(events, per_hour=args.per_hour,
                              per_day=args.per_day)
    human = ("الحصة: ساعة %d/%d، يوم %d/%d، مسموح: %s، "
             "إعادة الضبط %s" % (result["used_hour"],
             result["limit_hour"], result["used_day"],
             result["limit_day"], result["allowed"],
             result["resets_at_utc"]))
    return _emit_ok(out, result, human=human)


def cmd_perf_memory(args, out):
    """perf-memory — محاكاة نشر + ذاكرة أداء + جدولة ذكية."""
    from lib import perf_memory as _pm
    from lib import publish_sim as _ps
    try:
        action = args.perf_cmd
        if action == "simulate":
            script = [x.strip() for x in
                      (args.scenario or "success").split(",")
                      if x.strip()]
            names = ([args.platform] if args.platform
                     else list(_ps.PLATFORMS))
            platforms = {n: _ps.SimulatedPlatform(n, list(script))
                         for n in names}
            payload = {"title": args.title or "قصة محاكاة",
                       "text": args.text or "نص محاكاة",
                       "video_ref": args.video_ref or "sim.mp4"}
            store = {}
            report = _ps.run_publish(payload, platforms, store)
            if args.rerun:
                report["rerun"] = _ps.run_publish(
                    payload, platforms, store)
            lines = ["%s: %s%s" % (
                n, r["status"],
                " — " + r["note"] if r.get("note") else "")
                for n, r in report["results"].items()]
            out.result(report, human_lines=lines)
            return 0
        path = expand(args.file) if args.file else None
        if action == "feed":
            from lib import perf_feed as _pf
            report = _pf.feed_all(
                channel=args.channel, latest=args.latest,
                include_facebook=not args.no_facebook,
                path=path,
                ledger_path=(expand(args.ledger)
                             if args.ledger else None),
                cap=args.cap)
            out.result(report,
                       human_lines=_pf.format_feed(report).splitlines())
            return 0
        if action == "record":
            with open(expand(args.record_file),
                      encoding="utf-8") as fh:
                data = json.load(fh)
            rows = data if isinstance(data, list) else [data]
            saved = [_pm.append_record(r, path) for r in rows]
            out.result({"recorded": len(saved)},
                       human_lines=["سُجّل %d سجل أداء"
                                    % len(saved)])
            return 0
        loaded = _pm.load_records(path)
        records = loaded["records"]
        if action == "list":
            lines = ["%s | %s | %d مشاهدة | %s" % (
                r["platform"], r["title"], r["views"],
                r["published_at"]) for r in records]
            out.result({"count": len(records),
                        "bad_lines": loaded["bad_lines"],
                        "records": records},
                       human_lines=lines or ["لا سجلات أداء بعد"])
            return 0
        if action == "suggest":
            report = _pm.suggest(records)
            out.result(report, human_lines=_pm.format_suggest(
                report).splitlines())
            return 0
        if action == "schedule":
            report = _pm.schedule(records)
            lines = [report["note"]] + [
                "ساعة %d: وسيط %.1f (عينة %d)" % (
                    h["hour"], h["median"], h["n"])
                for h in report["suggested_hours"]]
            out.result(report, human_lines=lines)
            return 0
    except (ValueError, OSError) as e:
        out.result({"ok": False, "error": _friendly_error(e)},
                   human_lines=["فشل: %s" % _friendly_error(e)])
        return 1
    return 2


def cmd_today(cfg, out):
    """today — لوحة اليوم: حكم وفعل تالٍ وقصة تالية وعوائق.

    قراءة فقط بلا شبكة (lib.today): كل ما يُعرف محليًا من
    الطابور والإعداد ولقطات الأرقام وذاكرة الأداء، وما لا
    يُعرف محليًا يُسمّى «غير معروف» لا يُخترع."""
    from lib import today as _today
    report, text = _today.run_today(cfg)
    return _emit_ok(out, report, human=text)


def cmd_metrics_board(args, out):
    """لوحة أرقام موحدة + تحليل يوتيوب قبل الرفع (2026-12-13)."""
    from lib import metrics_board as _mb
    ledger = expand(args.ledger) if args.ledger else None
    if args.action == "quota":
        result = _mb.quota_status(cap=args.cap, path=ledger)
        human = ("حصة يوتيوب اليوم %s: مستهلك %d، سقف الاستوديو "
                 "%d، المتبقي تحت السقف %d (الرسمي %d/يوم)"
                 % (result["date"], result["used_today"],
                    result["studio_cap"],
                    result["remaining_under_cap"],
                    result["official_daily_limit"]))
        return _emit_ok(out, result, human=human)
    if args.action == "pre-upload":
        _bar = _make_progress("تحليل ما قبل الرفع", total=1,
                              json_mode=out.json_mode)
        _bar.step("قراءة القناة")
        result = _mb.pre_upload_summary(
            channel=args.channel, ledger_path=ledger, cap=args.cap)
        _bar.done()
        return _emit_ok(out, result,
                        human=_mb.format_pre_upload(result))
    # show/alert: مقارنة أسبوعية + تسجيل لقطة اليوم في السجل.
    _bar = _make_progress("لوحة الأرقام", total=1,
                          json_mode=out.json_mode)
    _bar.step("جمع أرقام المنصات")
    try:
        result = _mb.build_board(
            channel=args.channel, fb_page_id=args.fb_page,
            tiktok_dir=(expand(args.tiktok_dir)
                        if args.tiktok_dir else None),
            ledger_path=ledger, cap=args.cap,
            history_path=(expand(args.history)
                          if args.history else None),
            record_history=True, decline_threshold=args.threshold)
    finally:
        _bar.done()
    if args.action == "alert":
        return _emit_ok(out, result["decline"],
                        human=_mb.format_decline(result["decline"]))
    return _emit_ok(out, result, human=_mb.format_board(result))


def cmd_board(args, out):
    """لوحة مهام بالأدلة (OpenWorker جولة 2) — إيصالات صغيرة."""
    from lib import task_board as _tb
    board = _tb.TaskBoard(expand(args.file))
    refs = [r for r in args.refs.split(",") if r]
    try:
        if args.action == "add":
            if not args.title:
                return _emit_err(out, "add يحتاج --title", code=2)
            deps = [int(d) for d in args.deps.split(",") if d]
            result = board.add(args.title, assignee=args.assignee,
                               acceptance=args.acceptance, deps=deps)
        elif args.action == "list":
            result = board.list_items(state=args.state,
                                      assignee=args.assignee or None,
                                      after_item=args.after,
                                      limit=args.limit)
        elif args.action == "show":
            result = board.get_item(args.item)
        elif args.action == "comment":
            result = board.comment(
                args.item, args.author, args.body, refs=refs,
                needs_attention=args.needs_attention)
        elif args.action == "transition":
            result = board.transition(args.item, args.to, refs=refs,
                                      comment=args.body,
                                      author=args.author)
        elif args.action == "claim":
            result = board.claim(args.item, args.assignee)
        elif args.action == "status":
            result = board.set_status(args.item, args.body)
        elif args.action == "attach":
            result = board.attach_file(
                args.item, expand(args.path), caption=args.caption,
                author=args.author, artifact_id=args.artifact)
        elif args.action == "artifacts":
            result = board.list_artifacts(after_seq=args.after,
                                          limit=args.limit)
        elif args.action == "read-artifact":
            result = board.read_artifact(args.artifact,
                                         version=args.version)
        else:  # watchdog
            result = board.watchdog()
    except _tb.BoardError as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_run_policy(args, out):
    """سياسات تشغيل غير مراقب (OpenWorker جولة 2)."""
    from lib import run_policy as _rp
    try:
        if args.action == "attendance":
            result = _rp.attendance_decide(
                args.kind, attendance=args.attendance,
                terminal=args.terminal, mode=args.mode)
        elif args.action == "exit-code":
            result = {"outcome": args.outcome,
                      "exit_code": _rp.exit_code(args.outcome)}
        elif args.action == "retry":
            result = _rp.classify_provider_error(args.message)
        elif args.action == "trust-check":
            roots = []
            for part in args.roots.split(","):
                if not part:
                    continue
                path, _, mode = part.rpartition(":")
                roots.append({"path": expand(path or part),
                              "mode": mode or "read"})
            result = _rp.workspace_access(expand(args.path), roots)
        elif args.action == "url-check":
            result = _rp.url_allowed(
                args.url, [a for a in args.allow.split(",") if a])
        elif args.action == "spill":
            with open(expand(args.file), encoding="utf-8") as fh:
                result = _rp.spill_tool_result(
                    fh.read(), max_bytes=args.max_bytes,
                    out_dir=expand(args.out_dir) if args.out_dir
                    else None)
        elif args.action == "autonomy":
            ladder = _rp.EarnedAutonomy(
                expand(args.file or "runs/earned-autonomy.json"))
            if args.approved or args.denied:
                result = ladder.record(args.kind, args.scope,
                                       approved=args.approved)
            else:
                result = {"proposal": ladder.propose(args.kind,
                                                     args.scope),
                          "allowed": ladder.allowed(args.kind,
                                                    args.scope)}
        else:  # turn-summary
            with open(expand(args.file), encoding="utf-8") as fh:
                events = json.load(fh)
            result = _rp.turn_summary(events)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_mcp_kit(args, out, parser=None):
    """أنماط MCP (مسح modelcontextprotocol.io) — قراءة/تحقق."""
    from lib import mcp_patterns as _mp

    def _load(path):
        with open(expand(path), encoding="utf-8") as fh:
            return json.load(fh)

    try:
        if args.action == "discover":
            from lib.command_schema import export_schema
            schema = export_schema(parser, VERSION) if parser else {}
            result = _mp.discover_manifest(
                schema, version=VERSION,
                readonly_names=_READONLY_COMMANDS)
        elif args.action == "resource-match":
            result = {"match": _mp.resource_template_match(
                args.template, args.uri)}
        elif args.action == "prompt":
            result = _mp.render_prompt(
                args.template, json.loads(args.input or "{}"),
                [d.strip() for d in (args.declared or "").split(",")
                 if d.strip()])
        elif args.action == "elicitation-check":
            result = _mp.validate_elicitation(_load(args.file))
        elif args.action == "paginate":
            result = _mp.paginate(_load(args.file),
                                  cursor=args.cursor or None,
                                  page_size=args.page_size)
        elif args.action == "structured-check":
            data = _load(args.file)
            result = _mp.validate_structured(
                data.get("content"), data.get("outputSchema"))
        else:  # list-diff
            data = _load(args.file)
            result = _mp.list_changed_diff(data.get("old"),
                                           data.get("new"))
    except (_mp.MCPError, ValueError, OSError, TypeError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_agent_ui(args, out):
    """أنماط واجهة وكيلة (مسحا CopilotKit وAG-UI) — قراءة/تحقق."""
    from lib import agent_ui as _aui
    from lib import agui_protocol as _agp

    def _load(path):
        with open(expand(path), encoding="utf-8") as fh:
            text = fh.read().strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return [json.loads(line) for line in text.splitlines()
                    if line.strip()]

    try:
        if args.action == "events":
            events = _load(args.file)
            result = _aui.validate_event_stream(events)
            result["state"] = _aui.replay_state(events)
        elif args.action == "diff":
            result = {"delta": _aui.diff_state(
                json.loads(args.old), json.loads(args.new))}
        elif args.action == "apply":
            result = {"state": _aui.apply_delta(
                json.loads(args.state), json.loads(args.delta))}
        elif args.action == "spec":
            result = _aui.validate_ui_spec(_load(args.file))
        elif args.action == "context":
            ctx = _aui.ReadableContext()
            for name, entry in (_load(args.file) or {}).items():
                ctx.set(name, entry.get("value"),
                        ttl_seconds=entry.get("ttl_seconds", 3600))
            result = ctx.snapshot()
        elif args.action == "trajectories":
            result = _aui.trajectory_skill_proposals(
                _load(args.file), min_support=args.min_support)
        elif args.action == "suggestions":
            data = _load(args.file) or {}
            result = _aui.suggestions(data.get("state") or {},
                                      data.get("actions") or [])
        elif args.action == "protocol":
            events = _load(args.file)
            enf = _agp.enforce(events)
            result = {"enforce": {k: enf[k] for k in
                                  ("ok", "warnings", "fatal")},
                      "lifecycle": _agp.validate_protocol(
                          enf["events"])}
        elif args.action == "patch":
            result = {"state": _agp.apply_json_patch(
                json.loads(args.state), json.loads(args.delta))}
        elif args.action == "run-input":
            result = _agp.validate_run_input(_load(args.file))
        elif args.action == "resume-check":
            data = _load(args.file) or {}
            result = _agp.validate_resume(
                data.get("interrupts") or [],
                data.get("entries") or [],
                now_iso=data.get("now"))
        elif args.action == "capabilities":
            data = _load(args.file) or {}
            result = _agp.check_capabilities(
                data.get("capabilities") or data,
                events=data.get("events"))
        elif args.action == "version":
            result = _agp.negotiate_version(args.old, args.new)
        elif args.action == "usage":
            result = _agp.usage_totals(_load(args.file) or [])
        elif args.action == "messages":
            data = _load(args.file) or {}
            result = {"messages": _agp.reconcile_messages(
                data.get("current") or [],
                data.get("snapshot") or [])}
        elif args.action == "downgrade":
            fams = [f for f in (args.delta or "").split(",") if f]
            result = _agp.downgrade(_load(args.file), fams)
        else:  # sse: ملف أحداث -> إطارات، أو إطارات -> أحداث
            with open(expand(args.file), encoding="utf-8") as fh:
                text = fh.read()
            if text.lstrip().startswith("data:"):
                result = {"events": _agp.sse_decode(text)}
            else:
                result = {"sse": _agp.sse_encode(_load(args.file))}
    except (_aui.AgentUIError, _agp.AGUIError, ValueError, OSError,
            TypeError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_flow_graph(args, out):
    """رسم حالة تصريحي (مسح LangGraph): validate/run/resume/history/fork."""
    from lib import state_graph as _sg
    try:
        store = _sg.CheckpointStore(expand(args.root))
        if args.action == "history":
            result = {"thread": args.thread,
                      "checkpoints": store.history(args.thread)}
        elif args.action == "fork":
            result = store.fork(args.thread, args.from_step,
                                args.to_thread)
        else:
            with open(expand(args.spec), encoding="utf-8") as fh:
                spec = json.load(fh)
            if args.action == "validate":
                result = _sg.validate_spec(spec)
            elif args.action == "run":
                result = _sg.run_graph(
                    spec, initial=json.loads(args.input or "{}"),
                    thread=args.thread or None, store=store,
                    max_steps=args.max_steps)
            else:  # resume
                result = _sg.run_graph(
                    spec, thread=args.thread, store=store,
                    max_steps=args.max_steps,
                    resume_value=json.loads(args.resume or "null"),
                    _resuming=True)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_governance(args, out):
    """حوكمة وكلاء محلية (مسح open.bot): منح/طلبات/إنفاق/تدقيق."""
    from lib import governance as _gov
    try:
        if args.action == "policy-check":
            with open(expand(args.file), encoding="utf-8") as fh:
                rules = json.load(fh)
            subjects = {}
            for part in args.subjects.split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    subjects[k.strip()] = v.strip()
            result = _gov.policy_decide(rules, args.tool, subjects)
        elif args.action in ("access-request", "access-list",
                             "access-decide"):
            store = _gov.AccessRequests(
                expand(args.file or "runs/access-requests.json"))
            if args.action == "access-request":
                result = store.request(args.subject_kind,
                                       args.subject, args.tool,
                                       reason=args.reason)
            elif args.action == "access-list":
                result = {"requests": store.list(args.status)}
            else:
                result = store.decide(
                    args.request_id, args.approve, args.decided_by,
                    ttl_seconds=args.ttl_seconds or None)
        elif args.action == "spend-report":
            entries = []
            with open(expand(args.file), encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        entries.append(json.loads(line))
            caps = {}
            for part in args.caps.split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    caps[k.strip()] = float(v)
            result = _gov.spend_report(entries, caps=caps)
        elif args.action == "audit-export":
            events = []
            with open(expand(args.file), encoding="utf-8") as fh:
                for line in fh:
                    if line.strip():
                        events.append(json.loads(line))
            result = {"lines": _gov.audit_export(events)}
        elif args.action == "retention-plan":
            with open(expand(args.file), encoding="utf-8") as fh:
                files = json.load(fh)
            result = _gov.retention_plan(
                files, max_age_days=args.max_age_days or None,
                person=args.person or None)
        elif args.action == "ai-label":
            result = _gov.ai_label(expand(args.path), args.generator)
        elif args.action == "ai-label-verify":
            result = _gov.verify_ai_label(expand(args.path))
        else:  # skill-proposals
            with open(expand(args.file), encoding="utf-8") as fh:
                runs = json.load(fh)
            result = {"proposals": _gov.skill_proposals(
                runs, min_repeats=args.min_repeats)}
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_boundary(args, out):
    """سياسة حدود بسياق كامل + what-if (مسح CopilotKit/OpenBot)."""
    from lib import boundary_policy as _bp
    try:
        if args.action == "classify":
            result = {"tool": args.tool,
                      "intent": _bp.classify_tool(args.tool)}
        elif args.action == "endpoint-check":
            result = _bp.endpoint_check(
                args.url,
                [a for a in args.allow.split(",") if a])
        elif args.action == "what-if":
            rules = _bp.load_rules(expand(args.file))
            with open(expand(args.cases), encoding="utf-8") as fh:
                cases = json.load(fh)
            result = _bp.what_if(rules, cases)
        else:  # check
            rules = _bp.load_rules(expand(args.file))
            context = {}
            for part in args.context.split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    context[k.strip()] = v.strip()
            context.setdefault("tool", args.tool)
            result = _bp.decide(rules, context)
            result["audit"] = _bp.audit_line(result, context)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_routine_guard(args, out):
    """حارس روتينات: أرضية فاصل وسقف وإطفاء بعد إخفاق متكرر."""
    from lib import routine_guard as _rg
    guard = _rg.RoutineGuard(expand(args.file))
    try:
        if args.action == "add":
            result = guard.add(args.name, args.interval,
                               description=args.description)
        elif args.action == "list":
            result = guard.list_routines()
        elif args.action == "record":
            result = guard.record(args.name, ok=args.ok)
        elif args.action == "enable":
            result = guard.set_enabled(args.name, True)
        else:  # disable
            result = guard.set_enabled(args.name, False)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def _parse_now_arg(text):
    """--now: epoch رقمي أو ISO-8601؛ فارغ = الآن الحقيقي."""
    if not text:
        return time.time()
    try:
        return float(text)
    except ValueError:
        import datetime as _dt
        parsed = _dt.datetime.fromisoformat(
            text.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=_dt.timezone.utc)
        return parsed.timestamp()


def cmd_checkin_plan(args, out):
    """مخطط مقاطعات/متابعات: الآن/ملخص/موجز صباحي (قراءة فقط)."""
    from lib import checkin_plan as _cp
    try:
        if args.file == "-":
            items = json.loads(sys.stdin.read())
        else:
            with open(expand(args.file), encoding="utf-8") as fh:
                items = json.load(fh)
        result = _cp.plan(
            items, _parse_now_arg(args.now),
            quiet_start=args.quiet_start, quiet_end=args.quiet_end,
            daily_budget=args.budget, used_today=args.used,
            tz_offset_hours=args.tz_offset,
            digest_hour=args.digest_hour, brief_hour=args.brief_hour)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    lines = ["الآن %d — ملخص %d — موجز صباحي %d%s"
             % (result["counts"]["now"], result["counts"]["digest"],
                result["counts"]["morning_brief"],
                " (ساعات هدوء)" if result["quiet"] else "")]
    lines.extend("[%s] %s — %s | %s"
                 % (c["decision_ar"], c["title"], c["reason_ar"],
                    c["quick_decision"]) for c in result["cards"])
    return _emit_ok(out, result, human="\n".join(lines))


def cmd_credit_ledger(args, out):
    """دفتر رصيد ترويجي: منح أسبوعي ينتهي بعد 24 ساعة بلا ترحيل."""
    from lib import credit_ledger as _cl
    try:
        ledger = _cl.CreditLedger(
            expand(args.file),
            weekly_amount=args.weekly_amount or None)
        now = _parse_now_arg(args.now)
        if args.action == "grant":
            result = ledger.grant(now, force=args.force)
            human = ("مُنح %s — الرصيد %s"
                     % (result["granted"], result["balance"])
                     if result["granted"] else
                     "لا منح مستحق بعد — الرصيد %s"
                     % result["balance"])
        elif args.action == "spend":
            if not args.amount:
                raise ValueError("spend يحتاج --amount موجبًا")
            result = ledger.spend(
                args.amount, now,
                plan_remaining=args.plan_remaining)
            human = ("خُصم %s (رصيد %s + خطة %s) — المتبقي %s"
                     % (result["spent"], result["from_credit"],
                        result["from_plan"], result["balance"]))
        else:  # report
            result = ledger.report(now)
            human = ("الرصيد المتبقي %s — منح أسبوعي %s، "
                     "انتهى %s، صُرف رصيد %s/خطة %s"
                     % (result["balance"], result["weekly_amount"],
                        result["total_expired"],
                        result["total_spent_credit"],
                        result["total_spent_plan"]))
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=human)



def cmd_goal_loop(args, out):
    """حلقة هدف بمعايير قبول مقاسة: Plan ثم اعتماد ثم محاولات وحكم."""
    from lib import goal_loop as _gl

    def _pairs(text):
        result = {}
        for part in (text or "").split(","):
            part = part.strip()
            if not part:
                continue
            if "=" not in part:
                raise ValueError("صيغة اسم=قيمة: %r" % part)
            name, value = part.split("=", 1)
            result[name.strip()] = float(value)
        return result

    try:
        goal = _gl.GoalLoop(expand(args.file))
        now = _parse_now_arg(args.now)
        if args.action == "init":
            result = goal.init(
                args.title, args.criterion or [], now,
                max_attempts=args.max_attempts,
                plateau=args.plateau,
                deadline=(_parse_now_arg(args.deadline)
                          if args.deadline else None),
                baseline=_pairs(args.baseline))
        elif args.action == "approve":
            result = goal.approve(now, by=args.by)
        elif args.action == "amend":
            if not args.criterion:
                raise ValueError("amend يحتاج --criterion واحدًا")
            result = goal.amend_criterion(args.criterion[0], now)
        elif args.action == "attempt":
            result = goal.attempt(
                _pairs(args.values), now, note=args.note,
                evidence=args.evidence)
        elif args.action == "reopen":
            result = goal.reopen(
                now, reason=args.reason,
                extra_attempts=args.extra_attempts)
        elif args.action == "show":
            result = goal.show(now)
        else:  # verdict
            result = goal.verdict(now)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    lines = ["الهدف «%s»: %s — محاولات %d (متبقٍ %d)"
             % (result["title"], result["state_ar"],
                result["attempts"], result["attempts_left"])]
    for row in result["criteria"]:
        lines.append(
            "  %s %s %s%s: %s%s"
            % (row["name"], row["op"], row["target"], row["unit"],
               "غير مقاس" if not row["measured"] else row["value"],
               " ✓" if row["met"] else
               (" (تقدم %s%%)" % row["progress_pct"]
                if row["measured"] else "")))
    lines.append("التالي: %s" % result["next_ar"])
    return _emit_ok(out, result, human="\n".join(lines))


def cmd_research_kit(args, out):
    """عدّة بحث: خطة متوازية وسجل مصادر وتحقق ادعاءات."""
    from lib import research_kit as _rk
    try:
        result = _rk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_rk._human(result))


def cmd_reach_kit(args, out):
    """عدّة وصول مصادر: قنوات وdoctor وroute وخطة تثبيت آمنة."""
    from lib import reach_kit as _reach
    try:
        result = _reach.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_reach._human(result))


def cmd_html_frame(args, out):
    """تكوين تصريحي seekable: فحص ومعاينة وخطة رندر ومطابقة."""
    from lib import html_frame as _hf
    try:
        result = _hf.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_hf._human(result))


def cmd_visual_plan(args, out):
    """خطة بصرية وبواباتها قبل الرندر: explainer/readcheck/
    parallax/recompose/ref-probe/skill-gate — قراءة فقط."""
    from lib import visual_plan as _vp
    try:
        result = _vp.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_vp._human(result))


def cmd_remake_kit(args, out):
    """عدّة إعادة صنع أصلية: بنية/كاروسيل/مشروع/تصدير/حقوق."""
    from lib import remake_kit as _rk
    try:
        result = _rk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_rk._human(result))


def cmd_take_kit(args, out):
    """عدّة لقطات وحزمة تسليم أصلية: جلسة/قصّ/مزامنة/تسليم/مراجعة."""
    from lib import take_kit as _tk
    try:
        result = _tk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_tk._human(result))


def cmd_pipeline_kit(args, out):
    """عدّة خط إنتاج فيديو أصلية: خطة/طابور/مراجعة/بوابة."""
    from lib import pipeline_kit as _pk
    try:
        result = _pk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_pk._human(result))


def cmd_defense_kit(args, out):
    """عدّة دفاع أصلية: تدقيق/حادث/مقارنة/بوابة اعتماد."""
    from lib import defense_kit as _dk
    try:
        result = _dk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_dk._human(result))


def cmd_foss_kit(args, out):
    """عدّة اكتشاف برامج مفتوحة المصدر أصلية: بطاقة/بوابة/بحث/تثبيت آمن."""
    from lib import foss_kit as _fk
    try:
        result = _fk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_fk._human(result))


def cmd_saas_kit(args, out):
    """عدّة SaaS أصلية: خطة MVP/طبقة مجانية/تحقق/إطلاق/تسعير."""
    from lib import saas_kit as _sk
    try:
        result = _sk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_sk._human(result))


def cmd_opencode_kit(args, out):
    """عدّة وكيل برمجة محلي أصلية: نماذج مجانية/جلسة/أذونات/مهمة."""
    from lib import opencode_kit as _ok
    try:
        result = _ok.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_ok._human(result))


def cmd_llmfit_kit(args, out):
    """عدّة ملاءمة النماذج المحلية أصلية: ملاءمة/بطاقة/عتاد/بوابة تنزيل."""
    from lib import llmfit_kit as _lk
    try:
        result = _lk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_lk._human(result))


def cmd_rscode_kit(args, out):
    """عدّة إعادة البناء والقياس الصادق أصلية: توفير/تتبع/بوابة/تكلفة."""
    from lib import rscode_kit as _rk
    try:
        result = _rk.dispatch(args)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_rk._human(result))


def cmd_web_design_kit(args, out):
    """تدقيق تصميم محلي واستخراج ويب مرن من HTML جاهز."""
    from lib import web_design_kit as _wk
    try:
        if args.action == "contrast":
            result = _wk.check_contrast(
                args.fg, args.bg, args.font_px, args.bold)
            human = result["verdict_ar"]
        elif args.action == "audit":
            result = _wk.audit_html(
                _wk._read(expand(args.html)),
                _wk._read(expand(args.css)) if args.css else "")
            human = "النتيجة %d/100 — %s" % (
                result["score"], result["verdict_ar"])
        elif args.action == "robots":
            result = _wk.robots_allows(
                _wk._read(expand(args.robots)), args.url, args.agent)
            human = result["verdict_ar"]
        else:
            result = _wk.extract(
                _wk._read(expand(args.html)),
                _wk._parse_fields(args.field),
                source_url=args.url or None,
                robots_text=(_wk._read(expand(args.robots))
                             if args.robots else None),
                terms_ack=args.terms_ack)
            human = result["policy_ar"]
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=human)


def cmd_persona_video_kit(args, out):
    """ملف شخصية موثق وخطة لقطات باستمرارية وفحص فريمات."""
    from lib import persona_video_kit as _pv
    try:
        kit = _pv.PersonaVideoKit(expand(args.file))
        now = _parse_now_arg(args.now)
        if args.action == "init":
            result = kit.init(
                args.name, now, purpose=args.purpose,
                living=args.living, consent=args.consent,
                voice_clone=args.voice_clone,
                style_mimic=args.style_mimic, domain=args.domain)
        elif args.action == "source":
            src = _pv.parse_source(args.source)
            result = kit.add_source(
                src["title"], src["url"], src["kind"], now)
        elif args.action == "claim":
            claim = _pv.parse_claim(args.claim)
            result = kit.add_claim(
                claim["claim_type"], claim["text"], now,
                source=claim["source"], quote=args.quote)
        elif args.action == "trait":
            result = kit.add_trait(
                args.layer, args.text, now, source=args.source_name)
        elif args.action == "plan":
            result = kit.init_plan(
                args.title, args.total_seconds, args.character,
                args.wardrobe, args.lighting, args.setting, now)
        elif args.action == "shot":
            result = kit.add_shot(
                args.beat, args.seconds, args.shot_action,
                args.camera, now, caption=args.caption)
        elif args.action == "prompts":
            result = kit.prompts()
            return _emit_ok(
                out, result,
                human="\n".join(
                    "%d. %s" % (r["index"], r["prompt"])
                    for r in result["prompts"]))
        elif args.action == "frame":
            checks = {}
            for part in (args.checks or "").split(","):
                if "=" in part:
                    key, value = part.split("=", 1)
                    checks[key.strip()] = value.strip() in (
                        "1", "true", "yes", "نعم")
            result = kit.record_frame_check(
                args.shot_index, checks, now, drift=args.drift)
        else:
            result = kit.show(now)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=_pv.render_ar(result))


def cmd_teach(args, out):
    """تعليم إجراء باعتماد بشري + تسليم تحكم (OpenBot)."""
    from lib import teach_handover as _th
    store = _th.TeachStore(expand(args.file))
    try:
        if args.action == "record":
            steps = [s for s in args.steps.split(";") if s.strip()]
            result = store.record(args.name, steps, author=args.who)
        elif args.action == "approve":
            result = store.approve(args.name, version=args.version or None,
                                   approved_by=args.who)
        elif args.action == "show":
            result = store.show(args.name)
        elif args.action == "list":
            result = store.list_procedures()
        elif args.action == "guard":
            result = store.guard_action(args.name)
        else:  # handover-*
            result = store.handover(
                args.action.split("-", 1)[1], who=args.who,
                reason=args.reason)
    except (ValueError, OSError) as e:
        return _emit_err(out, _friendly_error(e), code=2)
    return _emit_ok(out, result, human=json.dumps(
        result, ensure_ascii=False, allow_nan=False))


def cmd_settings(cfg, args, out):
    """مركز إعدادات مجمّع للعرض — الأسرار محجوبة دائمًا."""
    from lib import settings_center as _settings
    if args.group and args.group not in [
            g["group"] for g in _settings.grouped_settings(cfg)]:
        return _emit_err(
            out, _settings.format_settings(cfg, group=args.group),
            code=2)
    return _emit_ok(
        out, {"groups": _settings.grouped_settings(cfg)},
        human=_settings.format_settings(cfg, group=args.group))


def cmd_transcode(args, out):
    """ترميز فيديو بسلسلة مسارات احتياطية (x264→x265→mpeg4)."""
    from lib import transcode_fallback as _tc
    try:
        result = _tc.transcode(expand(args.video),
                               expand(args.out),
                               requested=args.route)
    except (ValueError, _tc.TranscodeError) as e:
        return _emit_err(out, str(e),
                         hint="المسارات: auto, libx264, libx265, "
                              "mpeg4", code=1)
    lines = ["رُمّز عبر %s: %s (%.1f ميجا)"
             % (result["route"], result["output"],
                result["size_bytes"] / 1048576.0)]
    for entry in result["route_log"]:
        if not entry["ok"]:
            lines.append("  مسار %s فشل: %s"
                         % (entry["route"], entry["detail"]))
    return _emit_ok(out, result, human="\n".join(lines))


def cmd_compress_output(args, out):
    """ضغط مخرجات أمر مطوّل إلى ملخص حتمي (lib/output_compress)."""
    from lib import output_compress as _oc
    if args.file == "-":
        text = sys.stdin.read()
    else:
        try:
            with open(expand(args.file), encoding="utf-8",
                      errors="replace") as fh:
                text = fh.read()
        except OSError as e:
            return _emit_err(out, "تعذّرت قراءة ملف المخرجات: %s" % e,
                             hint="مرّر --file - للقراءة من stdin",
                             code=2)
    try:
        if args.command:
            result = _oc.compress_command_output(
                args.command, text, kind=args.kind)
        else:
            result = _oc.compress_output(text, kind=args.kind)
    except ValueError as e:
        return _emit_err(out, str(e), code=2)
    if args.detail:
        result = _oc.request_raw(result, args.detail) \
            if _oc.needs_raw(result, args.detail) else result
    lines = [result["summary"]]
    lines.extend("  فشل: %s" % f for f in result["failures"])
    lines.append("أسطر محذوفة: %d" % result["dropped_lines"])
    return _emit_ok(out, result, human="\n".join(lines))


def cmd_tools_compact(args, out, parser=None):
    """اكتشاف أدوات مضغوط: أسماء/تفصيل واحد/تعليمات أساسية."""
    from lib import compact_tools as _ct
    try:
        if args.tools_cmd == "describe":
            text = _ct.describe_tool(args.name, parser=parser)
            return _emit_ok(out, {"name": args.name, "detail": text},
                            human=text)
        if args.tools_cmd == "instructions":
            text = _ct.compact_instructions(parser=parser)
            return _emit_ok(out, {"instructions": text}, human=text)
        names = _ct.list_tool_names(parser=parser)
    except _ct.CompactToolsError as e:
        return _emit_err(out, str(e),
                         hint="جرّب: tools-compact list", code=2)
    return _emit_ok(out, {"tools": names, "count": len(names)},
                    human="\n".join(names))


def cmd_context_store(args, out):
    """مخزن سياق محلي FTS5: فهرسة/بحث مقتطفات/حالة جلسة."""
    from lib import context_store as _cs
    try:
        if args.ctx_cmd == "index":
            if args.file == "-":
                result = _cs.index_text(
                    sys.stdin.read(),
                    args.source or "stdin",
                    session=args.session or "",
                    db_path=args.db)
            else:
                result = _cs.index_file(
                    expand(args.file), source=args.source,
                    session=args.session or "", db_path=args.db)
            human = ("فُهرس %s: %d قطعة، %d بايت خام — البحث "
                     "يرجع مقتطفات فقط"
                     % (result["source"], result["chunks"],
                        result["raw_bytes"]))
        elif args.ctx_cmd == "batch":
            result = _cs.batch_index(
                [expand(f) for f in args.files],
                query=args.query, session=args.session or "",
                db_path=args.db)
            human = ("فُهرست %d ملفات: %d قطعة، %d بايت خام"
                     % (len(result["indexed"]),
                        result["total_chunks"],
                        result["total_raw_bytes"]))
            if "search" in result:
                human += "\n" + "\n".join(
                    "%s:%d %s" % (r["source"], r["start_line"],
                                  r["snippet"])
                    for r in result["search"]["results"])
        elif args.ctx_cmd == "search":
            result = _cs.search(
                args.query, limit=args.limit,
                session=args.session, db_path=args.db)
            human = "\n".join(
                "%s:%d %s" % (r["source"], r["start_line"],
                              r["snippet"])
                for r in result["results"]) or "لا نتائج"
            human += ("\nرجع %d بايت من %d خام (تقليل %.1f%%)"
                      % (result["returned_bytes"],
                         result["indexed_raw_bytes"],
                         result["reduction_pct"]))
        elif args.ctx_cmd == "snapshot":
            try:
                state = json.loads(args.state)
            except ValueError as e:
                return _emit_err(
                    out, "حالة الجلسة ليست JSON صالحًا: %s" % e,
                    hint='مثال: --state \'{"chapter": 4}\'',
                    code=2)
            result = _cs.snapshot(args.session, state,
                                  db_path=args.db)
            human = "حُفظت حالة الجلسة %s" % result["session"]
        elif args.ctx_cmd == "resume":
            result = _cs.resume(args.session, db_path=args.db)
            human = json.dumps(result["state"],
                               ensure_ascii=False, allow_nan=False)
        elif args.ctx_cmd == "stats":
            result = _cs.stats(db_path=args.db)
            human = ("المصادر %d، القطع %d، الخام %d بايت، "
                     "حالات الجلسات %d"
                     % (result["sources"], result["chunks"],
                        result["raw_bytes"], result["snapshots"]))
        elif args.ctx_cmd == "doctor":
            result = _cs.doctor(db_path=args.db)
            human = ("سليم ✅ FTS5 يعمل والقاعدة محلية"
                     if result["ok"] else
                     "مشكلة: سلامة=%s FTS5=%s"
                     % (result["integrity"], result["fts5"]))
        else:  # purge
            result = _cs.purge(source=args.source,
                               session=args.session,
                               all_=args.all, db_path=args.db)
            human = ("حُذفت %d قطعة و%d حالة جلسة"
                     % (result["deleted_chunks"],
                        result["deleted_snapshots"]))
    except _cs.ContextStoreError as e:
        return _emit_err(out, str(e),
                         hint="جرّب: context-store doctor",
                         code=2)
    return _emit_ok(out, result, human=human)


def cmd_puppet(args, out):
    """دمية ستيكمان: سرد الأوضاع أو ريندر إطارات PNG + QA."""
    from lib import code_animation as _ca
    if args.puppet_cmd == "poses":
        names = list(_ca.POSE_NAMES)
        return _emit_ok(out, {"poses": names},
                        human="\n".join(names))
    try:
        puppet = _ca.build_puppet(args.name)
        result = _ca.render_frames(puppet, fps=args.fps)
    except ValueError as e:
        return _emit_err(out, str(e), code=2)
    out_dir = expand(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    for i, frame in enumerate(result["frames"]):
        frame.save(os.path.join(out_dir, "frame-%04d.png" % i))
    result["beauty"].save(os.path.join(out_dir, "beauty.png"))
    result["identity"].save(os.path.join(out_dir, "identity.png"))
    qa = result["qa"]
    with open(os.path.join(out_dir, "qa.json"), "w",
              encoding="utf-8") as fh:
        json.dump(qa, fh, ensure_ascii=False, indent=1, default=str, allow_nan=False)
    doc = {"out_dir": out_dir, "frame_count": result["frame_count"],
           "fps": result["fps"], "size": list(result["size"]),
           "qa": qa}
    human = ("رُندرت %d إطارًا في %s (+ beauty/identity/qa.json) — "
             "QA الآلي يسمح بالمراجعة البصرية فقط ولا يعني قبولًا"
             % (result["frame_count"], out_dir))
    return _emit_ok(out, doc, human=human)


def _stage_gate_load(path):
    from lib import stage_gate as _sg
    if not os.path.isfile(path):
        return _sg.StageGate()
    with open(path, encoding="utf-8") as fh:
        return _sg.StageGate.from_dict(json.load(fh))


def cmd_stage_gate(args, out):
    """بوابة إنتاج مرحلية بحالة محفوظة: doctor→…→render-check."""
    from lib import stage_gate as _sg
    state_path = expand(args.state) if args.state else os.path.join(
        STUDIO_DIR, "runs", "stage-gate.json")
    if args.gate_cmd == "reset":
        if os.path.isfile(state_path):
            os.remove(state_path)
        return _emit_ok(out, {"state": "doctor", "reset": True},
                        human="أُعيدت البوابة إلى doctor وحُذف %s"
                              % state_path)
    try:
        gate = _stage_gate_load(state_path)
    except (OSError, ValueError, _sg.StageGateError) as e:
        return _emit_err(out, "حالة البوابة تالفة (%s): %s"
                         % (state_path, e),
                         hint="stage-gate reset لبدء نظيف", code=2)
    if args.gate_cmd == "status":
        report = gate.report()
        return _emit_ok(
            out, report,
            human="الحالة: %s — موافقة صالحة: %s"
                  % (report["state"],
                     "نعم" if report["approved"] else "لا"))
    try:
        if args.gate_cmd in ("doctor", "validate"):
            with open(expand(args.input), encoding="utf-8") as fh:
                payload = json.load(fh)
            if not isinstance(payload, dict):
                raise ValueError("ملف الإدخال يجب أن يكون قاموس JSON")
            if args.gate_cmd == "doctor":
                gate.run_doctor(payload)
            else:
                gate.run_validate(payload)
        elif args.gate_cmd == "preview":
            sample = expand(args.sample)
            if not os.path.isfile(sample):
                raise ValueError("ملف العينة غير موجود: %s" % sample)
            gate.make_preview(sample, seconds=args.seconds)
        elif args.gate_cmd == "approve":
            settings = {}
            if args.settings:
                with open(expand(args.settings),
                          encoding="utf-8") as fh:
                    settings = json.load(fh)
            gate.approve(args.note, settings=settings)
        elif args.gate_cmd == "render":
            gate.render()
    except (OSError, ValueError, _sg.StageGateError) as e:
        # فشل مغلق: الحالة بعد الإبطال تُحفظ كما هي (preview)
        # فلا تضيع حقيقة الإبطال بين الاستدعاءات.
        os.makedirs(os.path.dirname(state_path) or ".",
                    exist_ok=True)
        with open(state_path, "w", encoding="utf-8") as fh:
            json.dump(gate.to_dict(), fh, ensure_ascii=False, allow_nan=False)
        return _emit_err(out, str(e),
                         hint="stage-gate status لعرض الحالة",
                         code=1)
    os.makedirs(os.path.dirname(state_path) or ".", exist_ok=True)
    with open(state_path, "w", encoding="utf-8") as fh:
        json.dump(gate.to_dict(), fh, ensure_ascii=False, allow_nan=False)
    report = gate.report()
    return _emit_ok(out, report,
                    human="الحالة الآن: %s" % report["state"])


def cmd_trend_radar(args, out):
    """رادار الترندات والأفكار (بحث يوتيوب واحد لكل تشغيل)."""
    from lib import trend_radar as _tr
    try:
        result = _tr.run_radar(
            top_n=args.top_n,
            seen_path=(expand(args.seen_file)
                       if args.seen_file else None))
    except (_tr.TrendRadarError, ValueError) as e:
        return _emit_err(
            out, "مدخل trend-radar غير صالح: %s" % e, code=2)
    if args.ideas:
        doc = {"mode": "ideas",
               "ideas": result.get("ideas"),
               "ideas_total": result.get("ideas_total"),
               "query": result.get("query"),
               "quota": result.get("quota")}
        lines = ["رادار الأفكار — %d فكرة قصة:"
                 % len(result.get("ideas") or [])]
        for i, idea in enumerate(result.get("ideas") or [], 1):
            lines.append("%d) %s" % (i, idea.get("title")))
        lines.append("الأفكار اقتراحات فقط — بلا كتابة قصة وبلا نشر.")
        return _emit_ok(out, doc, human="\n".join(lines))
    return _emit_ok(out, result,
                    human=_tr.format_report(result))


def cmd_code_graph(args, out):
    """رسم الكود المعرفي (lib/code_graph — ast فقط)."""
    from lib import code_graph as _cg
    root = expand(args.root) if args.root else os.path.dirname(
        os.path.abspath(__file__))
    if not os.path.isdir(root):
        return _emit_err(
            out, "جذر الشجرة غير موجود: %s" % root, code=2)
    output = expand(args.output) if args.output else None
    try:
        path, graph = _cg.write_graph(root, output)
    except ValueError as e:
        return _emit_err(out, str(e), code=2)
    summary = _cg.summarize(graph)
    doc = {"path": path, "summary": summary}
    human = ("رسم الكود: %d عقدة، %d حافة، %d ملف — حُفظ في %s"
             % (summary.get("nodes", 0), summary.get("edges", 0),
                summary.get("files", 0), path))
    return _emit_ok(out, doc, human=human)


def cmd_ops(args, out):
    """أدوات التشغيل: status|pending|remind."""
    from lib import ops_status as _ops
    from lib import pending_tracker as _pt
    from lib import prepublish_reminder as _pr
    try:
        if args.ops_cmd == "status":
            status = _ops.build_status(
                runs_dir=_ibrahim_runs_dir(args))
            return _emit_ok(out, status,
                            human=_ops.format_status(status))
        if args.ops_cmd == "pending":
            runs_dir = _ibrahim_runs_dir(args)
            if args.pending_cmd == "add":
                item = _pt.add_decision(
                    args.title, detail=args.detail, due=args.due,
                    runs_dir=runs_dir)
                return _emit_ok(
                    out, {"item": item},
                    human="أُضيف القرار المعلق %s: %s"
                          % (item.get("id"), item.get("title")))
            if args.pending_cmd == "resolve":
                item = _pt.resolve_decision(args.id,
                                            runs_dir=runs_dir)
                return _emit_ok(
                    out, {"item": item},
                    human="حُلّ القرار %s: %s"
                          % (item.get("id"), item.get("title")))
            items = _pt.list_decisions(
                runs_dir, status=args.status or "pending")
            return _emit_ok(
                out, {"items": items, "count": len(items)},
                human=_pt.format_list(items))
        if args.ops_cmd == "remind":
            slot = {"time": args.slot,
                    "routine": args.routine,
                    "label": args.label or args.routine
                             or args.slot}
            asset = None
            if args.video or args.caption or args.image:
                asset = {"platform": args.platform,
                         "video": args.video,
                         "caption": args.caption,
                         "image": args.image}
                if args.title is not None:
                    asset["title"] = args.title
            result = _pr.remind(
                slot, asset=asset,
                runs_dir=_ibrahim_runs_dir(args))
            return _emit_ok(out, result,
                            human=result.get("text") or
                            _pr.format_reminder(result))
    except (_ops.OpsStatusError, _pt.PendingTrackerError,
            _pr.PrepublishReminderError, ValueError) as e:
        return _emit_err(out, "مدخل ops غير صالح: %s" % e, code=2)
    return 2


def main():
    # ثنائية اللغة (الجولة v0.1.41): وصف المساعدة يتبع LANG
    # من البيئة (العربي افتراضيًا)؛ و--lang العام يغلبها.
    _help_lang = i18n_lib.detect_lang(env=os.environ)
    _desc = ("Unified production line for story videos" if _help_lang == "en"
             else "خط إنتاج موحد لفيديوهات القصص")
    _epilog = ("For Arabic help: python3 studio.py help-ar"
               if _help_lang == "en"
               else "للمساعدة بالعربية: python3 studio.py help-ar")
    from lib.argparse_ar import ArabicArgumentParser
    ap = ArabicArgumentParser(prog="studio",
                              description=_desc,
                              epilog=_epilog)
    # --help الجذري ملخص عربي (بداية + مجموعات) لا جدار
    # 212 أمرًا؛ الكامل بـhelp-ar --all. وبيئة إنجليزية
    # (LANG) تبقي مساعدة argparse الإنجليزية بوصفها.
    if _help_lang != "en":
        ap.help_summary = help_ar.summary_text()
    # الجولة 8: --version يطبع الإصدار + حالة البعيد من سجل
    # المزامنة المحلي (بلا شبكة)؛ ونصه يُبنى قبل التحليل لأن
    # argparse يطبعه ويخرج فورًا.
    from lib import version_info as _version_info
    ap.add_argument("--version", action="version",
                    version=_version_info.format_version(
                        VERSION,
                        _version_info.read_sync_state(SYNC_LOG_PATH)))
    # الجولة v0.1.41: --lang على مستوى التطبيق (قبل الأمر) —
    # ar (الافتراضي دائمًا) أو en؛ وبلاه تُقرأ LANG/LANGUAGE
    # ثم مفتاح lang في config.yaml.
    ap.add_argument("--lang", choices=["ar", "en"], default=None,
                    help="CLI language: ar (Arabic, default) or en "
                         "(English) — اللغة: ar (العربية، الافتراضي) "
                         "أو en (الإنجليزية)")
    # الجولة v0.1.43: --noncommercial على مستوى التطبيق (قبل الأمر) —
    # إقرار بأن هذا التشغيل استخدام شخصي غير تجاري، فيُعفى من بوابة
    # الترخيص التجاري (فترة التجربة 30 يومًا). بلا العلَم يُفترض
    # الاستخدام تجاريًا وتطبَّق البوابة على الأوامر الإنتاجية.
    ap.add_argument("--noncommercial", action="store_true",
                    help="هذا التشغيل استخدام شخصي غير تجاري — يُعفى "
                         "من بوابة الترخيص التجاري (PolyForm "
                         "Noncommercial: الشخصي مجاني دائمًا)")
    # الجولة v0.1.63 (ع2): رايتا الجذر --json و--quiet — تمرران
    # إلى Output في كل الأوامر الجديدة (وثيقة JSON واحدة على
    # stdout عند --json، وإسقاط التقدّم عند --quiet).
    ap.add_argument("--json", action="store_true",
                    help="اطبع نتيجة الأمر JSON واحدًا على stdout "
                         "(بدل السطور البشرية العربية)")
    ap.add_argument("--quiet", action="store_true",
                    help="أسقط سطور التقدّم على stderr")
    sub = ap.add_subparsers(dest="cmd", required=True, parser_class=ArabicArgumentParser)
    sub.add_parser("today", help="لوحة اليوم: القصة التالية "
                                 "والعوائق والفعل التالي "
                                 "(قراءة فقط، بلا شبكة)")
    sub.add_parser("status", help="فحص حالة الطبقات الثلاث")
    sub.add_parser("version",
                   help="اطبع إصدار studio وحالة البعيد (بلا شبكة)")
    sub.add_parser("license",
                   help="حالة الترخيص وفترة التجربة (قراءة فقط)")
    p = sub.add_parser("help-ar",
                       help="مساعدة عربية — افتراضيًا ملخص "
                            "المجموعات (التجريبية مخفية)؛ ومع "
                            "--group مجموعة واحدة، ومع --all "
                            "الكل، ومع اسم أمر مساعدته وحده")
    p.add_argument("command", nargs="?", default=None,
                   help="اسم أمر واحد (مثال: daily) — بلاه ملخص")
    p.add_argument("--group", default=None,
                   choices=["video", "audio", "publish",
                            "growth", "ai", "reliability",
                            "team", "meta"],
                   help="مساعدة مجموعة واحدة فقط بدل الكل "
                        "(ومع --all تظهر تجريبيتها معلَّمة)")
    p.add_argument("--all", action="store_true",
                   help="المساعدة الكاملة لكل الأوامر بما فيها "
                        "التجريبية معلَّمة (بلاه ملخص "
                        "المجموعات)")
    p = sub.add_parser("doctor", help="فحص بيئة studio (PASS/FAIL صادق)")
    p.add_argument("--fix", action="store_true",
                   help="أنشئ config.yaml من المثال إن غاب")
    p.add_argument("--accounts", action="store_true",
                   help="أضف فحوصات الحسابات: فيسبوك/يوتيوب/Veo/"
                        "TikTok/Instagram (قراءة فقط)")
    p.add_argument("--llm", action="store_true",
                   help="أضف فحوصات سلسلة LLM: بوابة OmniRoute + "
                        "مساعد Gemini (قراءة فقط)")
    # الجولة v0.1.63 (ع20): --json يرجع تقرير ع20 ورمز خروج 7
    # عند أي FAIL. الافتراضي SUPPRESS حتى لا يمحو قيمة راية
    # الجذر --json حين تُمرَّر قبل الأمر.
    p.add_argument("--json", action="store_true",
                   default=argparse.SUPPRESS,
                   help="اطبع التقرير JSON: {ok, problems, warnings, "
                        "checks:[{id, status, message, fix}]}")
    sub.add_parser("llm-status",
                   help="حالة مزودي الذكاء: السلسلة + التهدئة + "
                        "عدادات اليوم (قراءة فقط)")
    p = sub.add_parser("voice-roster",
                       help="قائمة الأصوات: تحقق من ملف roster "
                            "(قراءة فقط)")
    vr = p.add_subparsers(dest="voice_roster_cmd", required=True, parser_class=ArabicArgumentParser)
    p_val = vr.add_parser("validate",
                          help="تحقق من ملف قائمة أصوات (PASS/FAIL)")
    p_val.add_argument("--file", required=True,
                       help="مسار ملف YAML لقائمة الأصوات")
    p = sub.add_parser("voice-clone",
                       help="استنساخ صوت: فحص حزمة (مقطع+نص حرفي+"
                            "موافقة) وتخطيط نص وكشف صيغة — محلي "
                            "قراءة فقط، بلا توليف")
    vc = p.add_subparsers(dest="voice_clone_cmd", required=True, parser_class=ArabicArgumentParser)
    p_pack = vc.add_parser("pack-check",
                           help="فحص حزمة صوت ref.wav+prompt.txt+"
                                "consent.txt")
    p_pack.add_argument("--dir", required=True,
                        help="مجلد حزمة الصوت")
    p_plan = vc.add_parser("text-plan",
                           help="تقطيع نص عند حدود الجمل للتوليف")
    p_plan.add_argument("--text", default=None, help="النص مباشرة")
    p_plan.add_argument("--file", default=None, help="ملف النص")
    p_sniff = vc.add_parser("sniff",
                            help="كشف صيغة ملف صوت من بايتاته")
    p_sniff.add_argument("--file", required=True, help="ملف الصوت")

    p = sub.add_parser("local-ai",
                       help="أنماط خادم نماذج محلي: تقدير ذاكرة وترتيب "
                            "ملاءمة وفحص قدرات/طلبات/أخطاء/اكتشاف/"
                            "إعداد/تخزين — محلي قراءة فقط بلا خادم")
    la = p.add_subparsers(dest="local_ai_cmd", required=True, parser_class=ArabicArgumentParser)
    p_est = la.add_parser("estimate", help="تقدير ذاكرة نموذج وحكم ملاءمة")
    p_est.add_argument("--params-b", type=float, required=True,
                       help="المعلمات بالمليار")
    p_est.add_argument("--quant", default="q4_k_m", help="التكميم")
    p_est.add_argument("--context", type=int, default=8192,
                       help="حجم السياق")
    p_est.add_argument("--ram-gb", type=float, default=None)
    p_est.add_argument("--vram-gb", type=float, default=None)
    p_est.add_argument("--layers", type=int, default=None)
    p_est.add_argument("--kv-heads", type=int, default=None)
    p_est.add_argument("--head-dim", type=int, default=None)
    p_rank = la.add_parser("rank", help="ترتيب نماذج بملاءمة العتاد")
    p_rank.add_argument("--file", required=True,
                        help="JSON: قائمة أو {models:[...]}")
    p_rank.add_argument("--ram-gb", type=float, default=None)
    p_rank.add_argument("--vram-gb", type=float, default=None)
    p_rank.add_argument("--context", type=int, default=8192)
    p_fit = la.add_parser("fit", help="فحص قدرة/وسائط نموذج قبل الإرسال")
    p_fit.add_argument("--file", required=True, help="JSON بيان النموذج")
    p_fit.add_argument("--need", default=None, help="قدرة مطلوبة")
    p_fit.add_argument("--input", default=None,
                       help="وسائط إدخال بفواصل: text,image,audio")
    p_fit.add_argument("--output", default=None,
                       help="وسائط إخراج بفواصل")
    p_fit.add_argument("--context", type=int, default=None)
    p_req = la.add_parser("request-check",
                          help="تحقق طلب متوافق OpenAI قبل الإرسال")
    p_req.add_argument("--endpoint", required=True,
                       help="نقطة النهاية: chat/embeddings/images/speech/rerank/...")
    p_req.add_argument("--file", required=True, help="JSON الحمولة")
    p_err = la.add_parser("error-parse", help="تحليل غلاف خطأ وتصنيفه")
    p_err.add_argument("--file", required=True, help="JSON الخطأ")
    p_err.add_argument("--status", type=int, default=None)
    p_err.add_argument("--retry-after", default=None)
    p_dis = la.add_parser("discovery-check",
                          help="فحص بيان اكتشاف .well-known")
    p_dis.add_argument("--file", required=True)
    p_cfg = la.add_parser("config-check",
                          help="فحص إعداد نموذج YAML/JSON")
    p_cfg.add_argument("--file", required=True)
    p_gg = la.add_parser(
        "gguf-card",
        help="بطاقة GGUF ممسوحة: كوانتيزات وملاءمة وبوابة حقوق")
    p_gg.add_argument("--ram-gb", type=float, default=None)
    p_gg.add_argument("--vram-gb", type=float, default=None)
    p_gg.add_argument("--context", type=int, default=8192)
    p_gg.add_argument("--need-language", default=None,
                      help="لغة مطلوبة مثل ar أو en")
    p_gg.add_argument("--commercial", action="store_true")
    p_gg.add_argument("--bypass-platform-rules", action="store_true",
                      help="إعلان نية تجاوز ضوابط — يغلق البوابة")
    p_eng = la.add_parser(
        "engines",
        help="خطة محرك محلي: إعادة استخدام القائم وبوابة تعريض شبكي")
    p_eng.add_argument("--present", default=None,
                       help="محركات موجودة بفواصل: ollama,lm-studio,...")
    p_eng.add_argument("--expose-lan", action="store_true",
                       help="نية تعريض الواجهة على الشبكة")
    p_eng.add_argument("--token", action="store_true",
                       help="توكن/رمز مرور مضبوط للتعريض")
    p_cat = la.add_parser(
        "catalog",
        help="كتالوج مسارات وسائط يعلّم ملاءمة العتاد قبل التنزيل")
    p_cat.add_argument("--ram-gb", type=float, default=None)
    p_cat.add_argument("--vram-gb", type=float, default=None)
    p_cat.add_argument("--modality", default=None,
                       help="الوسيط: text/image/audio/video")
    p_bud = la.add_parser(
        "budget",
        help="خطة اختيار نموذج محلي (ومنها مزال الرقابة) بميزانية "
             "ذاكرة وسلم تكميم/سياق وقرص — استخدام شخصي مشروع "
             "فقط، بلا تنزيل أو تثبيت")
    p_bud.add_argument("--params-b", type=float, required=True,
                       help="حجم النموذج بالمعلمات بالمليار")
    p_bud.add_argument("--ram-gb", type=float, default=None)
    p_bud.add_argument("--vram-gb", type=float, default=None)
    p_bud.add_argument("--disk-free-gb", type=float, default=None,
                       help="القرص الحر بالجيجا لحكم كفاية التخزين")
    p_bud.add_argument("--desktop-gb", type=float, default=1.0,
                       help="احتياطي VRAM لسطح المكتب بالجيجا")
    p_bud.add_argument("--model-name", default=None,
                       help="اسم النموذج المحلي المرشح")
    p_bud.add_argument("--model-license", default=None,
                       help="ترخيص النموذج المعلن")
    p_bud.add_argument("--uncensored", action="store_true",
                       help="النموذج المرشح مزال الرقابة")
    p_bud.add_argument(
        "--lawful-personal-use", action="store_true",
        help="إقرار أن الاستخدام شخصي مشروع على جهازك فقط")
    p_bud.add_argument(
        "--intended-use", default="personal-lawful",
        help="الغرض المعلن؛ المقبول فقط personal-lawful")
    p_sto = la.add_parser("storage", help="تقرير تخزين نماذج من جرد JSON")
    p_sto.add_argument("--file", required=True)

    p = sub.add_parser("music-gen",
                       help="أنماط توليد موسيقى محلي: بطاقة نموذج "
                            "وملاءمة عتاد وبوابة ترخيص/مبلغ وخطة "
                            "خلفية وفحص حزمة — قراءة فقط بلا تنزيل")
    mg = p.add_subparsers(dest="music_gen_cmd", required=True, parser_class=ArabicArgumentParser)
    mg.add_parser("card", help="بطاقة النموذج الممسوح وإعداداته")
    p_mg = mg.add_parser("fit", help="حكم ملاءمة عتاد لكل إعداد")
    p_mg.add_argument("--ram-gb", type=float, default=None)
    p_mg.add_argument("--vram-gb", type=float, default=None)
    p_mg.add_argument("--disk-free-gb", type=float, default=None)
    p_mg = mg.add_parser("license", help="بوابة ترخيص الأوزان")
    p_mg.add_argument("--revenue-usd", type=float, default=None)
    p_mg.add_argument("--hosted-service", action="store_true")
    p_mg.add_argument("--product", action="store_true")
    p_mg.add_argument("--imitates-singer", action="store_true")
    p_mg.add_argument("--singer-consent", action="store_true")
    p_mg = mg.add_parser("plan", help="خطة خلفية آلية تحت الراوي")
    p_mg.add_argument("--mood", default="دافئ")
    p_mg.add_argument("--seconds", type=int, default=60)
    p_mg.add_argument("--seed", type=int, default=7)
    p_mg = mg.add_parser("pack-check",
                         help="فحص حزمة طلب prompt+rights")
    p_mg.add_argument("--dir", required=True)
    p_mg = mg.add_parser("paid-gate", help="بوابة مبلغ لمسار مدفوع")
    p_mg.add_argument("--service", required=True)
    p_mg.add_argument("--amount", type=float, required=True)
    p_mg.add_argument("--approved-amount", type=float, default=None)


    p = sub.add_parser("transcript-edit",
                       help="تحرير بحذف كلمات من تفريغ موقوت: خطة "
                            "قص قابلة للتراجع بلا رندر — قراءة فقط")
    te_ = p.add_subparsers(dest="transcript_edit_cmd", required=True, parser_class=ArabicArgumentParser)
    te_.add_parser("card", help="بطاقة الموقع الممسوح وحكمه")
    p_te = te_.add_parser("plan", help="خطة قص من تفريغ كلمات موقوت")
    p_te.add_argument("--file", required=True,
                      help="ملف JSON: [{word,start,end}]")
    p_te.add_argument("--delete", default="",
                      help="عبارات تحذف مفصولة بـ;")
    p_te.add_argument("--fillers", action="store_true",
                      help="احذف كلمات الحشو العربية الشائعة")

    p = sub.add_parser("caption-edit",
                       help="مفتّش كابشنات على عبارات JSON أو SRT: "
                            "فحص وبحث/استبدال وإعادة توقيت وتقسيم "
                            "ودمج وكلمة-بكلمة وتحويل — بلا كتابة "
                            "إلا --out لملف جديد، والأصل لا يُمس")
    ce_ = p.add_subparsers(dest="caption_edit_cmd", required=True, parser_class=ArabicArgumentParser)
    for _name, _help in (
            ("check", "فحص ثوابت العبارات (ترتيب/تداخل/مدة)"),
            ("replace", "بحث واستبدال في نصوص العبارات"),
            ("retime", "إزاحة/تمديد التوقيتات حول نقطة ارتكاز"),
            ("split", "تقسيم عبارة عند كلمة (رقمها يبدأ من 1)"),
            ("merge", "دمج عبارة مع تاليتها (رقمها يبدأ من 1)"),
            ("words", "كلمة على الشاشة كل مرة"),
            ("export", "تحويل بين SRT وعبارات JSON")):
        p_ce = ce_.add_parser(_name, help=_help)
        p_ce.add_argument("--file", required=True,
                          help="ملف .srt أو JSON عبارات "
                               "[{text,start,end}]")
        if _name == "replace":
            p_ce.add_argument("--old", required=True, help="النص المطلوب")
            p_ce.add_argument("--new", required=True, help="النص البديل")
            p_ce.add_argument("--count", type=int, default=None,
                              help="أقصى عدد استبدالات (افتراضي: الكل)")
        elif _name == "retime":
            p_ce.add_argument("--shift", type=float, default=0.0,
                              help="إزاحة بالثواني")
            p_ce.add_argument("--scale", type=float, default=1.0,
                              help="مقياس تمديد التوقيت")
            p_ce.add_argument("--anchor", type=float, default=0.0,
                              help="نقطة ارتكاز التمديد بالثواني")
        elif _name == "split":
            p_ce.add_argument("--index", type=int, required=True,
                              help="رقم العبارة (يبدأ من 1)")
            p_ce.add_argument("--at-word", type=int, default=None,
                              help="عدد كلمات الجزء الأول")
        elif _name == "merge":
            p_ce.add_argument("--index", type=int, required=True,
                              help="رقم العبارة (يبدأ من 1)")
        elif _name == "words":
            p_ce.add_argument("--min-word-seconds", type=float,
                              default=0.18,
                              help="أقصر مدة كلمة قبل دمجها بتاليتها")
        if _name != "check":
            p_ce.add_argument("--out", default=None,
                              help="ملف جديد للنتيجة (.srt أو .json) "
                                   "— الكتابة فوق الإدخال مرفوضة")

    p = sub.add_parser("video-breakdown",
                       help="تفكيك فيديو لقطة بلقطة: بطاقة طبقات "
                            "مشاهَد/مستنتَج وحكم إنتاج بالأدلة وخطة "
                            "إعادة صنع ضمن سقف Veo — قراءة فقط")
    vb = p.add_subparsers(dest="video_breakdown_cmd", required=True, parser_class=ArabicArgumentParser)
    p_vb = vb.add_parser("card", help="بطاقة تفكيك من ملف فيديو")
    p_vb.add_argument("--video", required=True)
    p_vb.add_argument("--evidence", default=None,
                      help="أدلة لكل لقطة: 1:aigc_tag;2:natural_light")
    p_vb = vb.add_parser("classify", help="حكم إنتاج لقطة من أدلة")
    p_vb.add_argument("--evidence", default="",
                      help="مفاتيح أدلة مفصولة بفواصل")
    p_vb = vb.add_parser("remake-plan", help="خطة إعادة صنع بدفعات")
    p_vb.add_argument("--shots", type=int, required=True)
    p_vb.add_argument("--seconds", type=int, default=55)
    p_vb.add_argument("--clips-per-day", type=int, default=None)
    p_vb.add_argument("--rights", action="store_true",
                      help="إعلان أن مواد الإعادة بحقوقك")


    p = sub.add_parser("parity-ledger",
                       help="دفتر تغطية/تكافؤ محسوب من أجزاء بحالات "
                            "وفحص مسمّى ومستبعد عمدًا بقرار، وقياس "
                            "أداء بوسيط عينات خام — قراءة فقط")
    pl_ = p.add_subparsers(dest="parity_ledger_cmd", required=True, parser_class=ArabicArgumentParser)
    pl_.add_parser("card", help="بطاقة المشروع الممسوح وحكمه")
    p_pl = pl_.add_parser("check", help="تغطية محسوبة من دفتر JSON")
    p_pl.add_argument("--file", required=True,
                      help="ملف JSON: [{name,status,check?,reason?,area?}]")
    p_pl = pl_.add_parser("bench", help="وسيط عينات قياس خام")
    p_pl.add_argument("--samples", required=True, help="أرقام بفواصل، 3+")
    p_pl.add_argument("--unit", default="ثانية")
    p_pl.add_argument("--method", default=None, help="طريقة القياس المعلنة")

    p = sub.add_parser("fleet",
                       help="أسطول وكلاء متوازيين: خطة مساحات معزولة "
                            "وملاحظات مراجعة وحدود استخدام ومحفزات "
                            "وبحث قفز ونقل سياق — محلي قراءة فقط")
    fl = p.add_subparsers(dest="fleet_cmd", required=True, parser_class=ArabicArgumentParser)
    p_fl = fl.add_parser("plan", help="خطة مساحات وطبقات توازٍ وتعارض")
    p_fl.add_argument("--file", required=True,
                      help="JSON: قائمة مهام أو {tasks:[...]}")
    p_fl = fl.add_parser("review", help="ملاحظات مراجعة على سطور diff")
    p_fl.add_argument("--diff", required=True, help="ملف diff")
    p_fl.add_argument("--file", required=True,
                      help="JSON: قائمة ملاحظات أو {notes:[...]}")
    p_fl = fl.add_parser("usage", help="حدود استخدام حسابات وكلاء")
    p_fl.add_argument("--file", required=True,
                      help="JSON: قائمة حسابات أو {accounts:[...]}")
    p_fl = fl.add_parser("trigger", help="فحص جدول/محفز وإطلاقه التالي")
    p_fl.add_argument("--file", required=True, help="JSON المواصفة")
    p_fl = fl.add_parser("jump", help="بحث قفز ضبابي في مساحات/تبويبات")
    p_fl.add_argument("--file", required=True,
                      help="JSON: قائمة عناصر أو {items:[...]}")
    p_fl.add_argument("--query", required=True, help="نص البحث")
    p_fl = fl.add_parser("move", help="نقل سياق محادثة/طرفية بلا فقد")
    p_fl.add_argument("--file", required=True,
                      help="JSON: قائمة رسائل أو {messages:[...]}")
    p_fl.add_argument("--to", required=True, choices=["chat", "terminal"],
                      help="الوجهة")
    p = sub.add_parser("case-router",
                       help="توجيه حالات تحليل ساكن: سيناريو وبوابة "
                            "نطاق وسلسلة أدلة وفهرس أدوات — محلي "
                            "قراءة فقط، أنماط الهجوم مرفوضة")
    cr = p.add_subparsers(dest="case_router_cmd", required=True, parser_class=ArabicArgumentParser)
    p_cr = cr.add_parser("route", help="وصف مهمة ← سيناريو ساكن")
    p_cr.add_argument("--hint", required=True, help="وصف المهمة/الملف")
    p_cr = cr.add_parser("scope-check", help="بوابة تفويض/ملكية/شبكة")
    p_cr.add_argument("--file", required=True, help="JSON الحالة")
    p_cr = cr.add_parser("evidence-check",
                         help="سلسلة دليل←نتيجة←مسار")
    p_cr.add_argument("--file", required=True, help="JSON الرسم")
    p_cr = cr.add_parser("tool-index", help="وجود أدوات محلية")
    p_cr.add_argument("--tools", default="",
                      help="أسماء مفصولة بفواصل (فارغ = الكل)")
    p_cr = cr.add_parser("regression", help="انحدار توجيه")
    p_cr.add_argument("--file", required=True,
                      help="JSON: قائمة حالات أو {cases:[...]}")
    p_cr = cr.add_parser("journal", help="دروس دفتر ميداني نظيفة")
    p_cr.add_argument("--file", required=True,
                      help="JSON: قائمة مدخلات أو {entries:[...]}")
    p = sub.add_parser("prompt-bank",
                       help="بنك برومبتات أصلي مصنّف: بحث وملء "
                            "متغيرات وفحص بنك خارجي — محلي قراءة فقط")
    pb = p.add_subparsers(dest="prompt_bank_cmd", required=True, parser_class=ArabicArgumentParser)
    p_pb = pb.add_parser("list", help="كل القوالب أو فئة منها")
    p_pb.add_argument("--category", default="", help="اسم الفئة")
    p_pb.add_argument("--fav", action="store_true",
                      help="المفضلة فقط")
    p_pb = pb.add_parser("fav", help="بدّل مفضلة قالب")
    p_pb.add_argument("--template-id", required=True,
                      help="معرّف القالب من list")
    p_pb.add_argument("--remove", action="store_true",
                      help="إزالة من المفضلة فقط")
    p_pb = pb.add_parser("recent", help="آخر قوالب استُخدمت")
    p_pb.add_argument("--limit", type=int, default=10,
                      help="أقصى عدد (افتراضي 10)")
    p_pb = pb.add_parser("search", help="بحث بكلمات في القوالب")
    p_pb.add_argument("query_pos", nargs="?", default=None,
                      help="كلمات البحث (موضعيًا: search هوك)")
    p_pb.add_argument("--query", default=None,
                      help="كلمات البحث (بديل --query هوك)")
    p_pb.add_argument("--category", default="", help="اسم الفئة")
    p_pb = pb.add_parser("render", help="املأ قالبًا بمتغيراته")
    p_pb.add_argument("--template-id", required=True,
                      help="معرّف القالب من list")
    p_pb.add_argument("--var", action="append", default=[],
                      metavar="اسم=قيمة",
                      help="قيمة متغير (تُكرر لكل متغير)")
    p_pb.add_argument("--example", action="store_true",
                      help="املأ الناقص بقيم المثال مع عدّاد اكتمال")
    p_pb = pb.add_parser("check",
                         help="فحص بنك JSON خارجي بلا استيراد")
    p_pb.add_argument("--file", required=True,
                      help="JSON: قائمة أو {prompts:[...]}")
    pb.add_parser("stats", help="عدد القوالب بكل فئة")
    p_pb = pb.add_parser("export",
                         help="مكتبة نسخ جاهزة بماركداون واحد")
    p_pb.add_argument("--category", default="",
                      help="فئة واحدة فقط (اختياري)")
    p = sub.add_parser("recycle",
                       help="إعادة تدوير أفضل فيديوهاتنا مسودات "
                            "مراجعة وفحص تشابه قبل النشر ضد "
                            "منشوراتنا فقط — لا نشر تلقائي")
    rc = p.add_subparsers(dest="recycle_cmd", required=True, parser_class=ArabicArgumentParser)
    p_rc = rc.add_parser(
        "drafts",
        help="مسودات اقتباس+مدونة+لغز من الأعلى مشاهدات")
    p_rc.add_argument("--file",
                      help="JSON أرقام فيديوهاتنا {videos:[...]}")
    p_rc.add_argument("--youtube", action="store_true",
                      help="أرقام قناتنا الرسمية بمفتاح المستخدم")
    p_rc.add_argument("--channel",
                      help="قناة يوتيوب (الافتراضي من config: "
                           "metrics.youtube_channel)")
    p_rc.add_argument("--latest", type=int, default=50,
                      help="أحدث كم فيديو يُفحص (افتراضي 50)")
    p_rc.add_argument("--top", type=int, default=5,
                      help="عدد الأفضل مشاهدات (افتراضي 5)")
    p_rc.add_argument("--out",
                      help="مجلد كتابة مسودات Markdown للمراجعة")
    p_rc = rc.add_parser(
        "similarity",
        help="فحص تشابه نص مرشح مع منشوراتنا السابقة فقط")
    p_rc.add_argument("--text", help="النص المرشح مباشرة")
    p_rc.add_argument("--text-file", help="ملف النص المرشح")
    p_rc.add_argument("--corpus",
                      help="مدونة منشوراتنا JSON/JSONL أو ملف "
                           "طابور قصص (افتراضي الطابور)")
    p_rc.add_argument("--exclude-title",
                      help="عنوان القصة نفسها لاستبعادها")
    p = sub.add_parser(
        "growth-kit",
        help="مقترحات قصص من تعليقات الجمهور، مصغرات A/B "
             "مربوطة بالأداء، وتتبع سلاسل عبر المنصات")
    gc = p.add_subparsers(dest="growth_cmd", required=True, parser_class=ArabicArgumentParser)
    p_g = gc.add_parser(
        "proposals",
        help="مقترحات قصص مرقمة من أسئلة/طلبات تعليقات حقيقية")
    p_g.add_argument("--file", required=True,
                     help="JSON تعليقات [{text, likes}]")
    p_g.add_argument("--top", type=int, default=10,
                     help="عدد المقترحات (افتراضي 10)")
    p_g.add_argument("--queue",
                     help="ملف طابور عناوين لتنبيه التكرار")
    p_g = gc.add_parser(
        "thumb-ab", help="2-3 مصغرات بهوكات مختلفة للفيديو نفسه")
    p_g.add_argument("--video", required=True, help="ملف الفيديو")
    p_g.add_argument("--title", required=True, help="عنوان القصة")
    p_g.add_argument("--out", required=True, help="مجلد المتغيرات")
    p_g.add_argument("--count", type=int, default=3,
                     help="2 أو 3 (افتراضي 3)")
    p_g.add_argument("--hooks",
                     help="هوكات مفصولة بـ | بدل الاقتراح المحلي")
    p_g = gc.add_parser(
        "thumb-record",
        help="تسجيل أي متغير مصغرة اختير/أدى (بمصدر الرقم)")
    p_g.add_argument("--variant", required=True, help="a أو b أو c")
    p_g.add_argument("--views", type=int, help="مشاهدات حقيقية")
    p_g.add_argument("--source", help="مصدر رقم المشاهدات")
    p_g.add_argument("--perf-file",
                     help="ملف ذاكرة أداء لربط الأداء به")
    p_g.add_argument("--platform", default="youtube")
    p_g.add_argument("--published-at", help="تاريخ نشر ISO")
    p_g.add_argument("--duration-s", type=float)
    p_g = gc.add_parser(
        "series-add", help="تسجيل جزء سلسلة على منصة")
    p_g.add_argument("--series", required=True, help="اسم السلسلة")
    p_g.add_argument("--part", type=int, required=True)
    p_g.add_argument("--platform", required=True,
                     help="المنصة: facebook/youtube/tiktok")
    p_g.add_argument("--url", help="رابط المنشور")
    p_g.add_argument("--file", help="سجل سلاسل بديل")
    p_g = gc.add_parser(
        "series-show", help="ما نُشر أين وما ينقص لكل جزء")
    p_g.add_argument("--series", help="سلسلة واحدة فقط")
    p_g.add_argument("--file", help="سجل سلاسل بديل")
    p_g = gc.add_parser(
        "slot-plan",
        help="خطة تجربة مواعيد نشر بالتناوب + سلّم مدة "
             "(اقتراح مراجعة، لا تغيير كرونات)")
    p_g.add_argument("--hours", required=True,
                     help="ساعات مرشحة مفصولة بفواصل، مثل 9,17,22")
    p_g.add_argument("--days", type=int, default=9)
    p_g.add_argument("--per-day", type=int, default=3)
    p_g.add_argument("--followers", type=int,
                     help="متابعون لسلّم المدة المقترح")
    p_g.add_argument("--trials",
                     help="JSON تجارب [{hour,views,source}] للحكم")
    p_g = gc.add_parser(
        "pronounce-check",
        help="قاموس نطق عربي: تطبيق المشكول وتنبيه المشكوك قبل التسجيل")
    p_g.add_argument("--text", help="نص السكربت مباشرة")
    p_g.add_argument("--text-file", help="ملف نص السكربت")
    p_g.add_argument("--file", help="قاموس نطق بديل")
    p_g = gc.add_parser(
        "pronounce-add", help="إضافة كلمة مشكولة لقاموس النطق المتراكم")
    p_g.add_argument("--word", required=True)
    p_g.add_argument("--say", required=True, help="النطق المشكول")
    p_g.add_argument("--file", help="قاموس نطق بديل")
    for _name, _help in (
            ("retention-link", "ربط الاحتفاظ بأنواع جمل الافتتاح"),
            ("viral-alert", "منبّه فيديو بيولّع وحزمة تصرف للمراجعة"),
            ("funnel", "قمع كتب/مدونة: زيارات ومهتمون لكل قصة"),
            ("question-bank", "بنك أسئلة جمهور حقيقية وبذور هوكات")):
        p_g = gc.add_parser(_name, help=_help)
        p_g.add_argument("--file", required=True,
                         help="JSON أرقام/تعليقات حقيقية بمصدرها")
    p = sub.add_parser(
        "dilemma-votes",
        help="عدّ أصوات المعضلة «اكتب 1 أو 2» أو كلمة مفتاحية "
             "من ملف تعليقات (قراءة فقط — لا رد ولا رسائل)")
    p.add_argument("--file", required=True,
                   help="ملف تعليقات JSON ({data:[{text}]}) أو "
                        "JSONL أو سطر لكل تعليق")
    p.add_argument("--options", default="1,2",
                   help="الخيارات مفصولة بفواصل (افتراضي 1,2 — "
                        "أو كلمات مثل free llm,later)")
    p.add_argument("--no-dedupe", action="store_true",
                   help="احسب كل تعليق ولو تكرر المؤلف "
                        "(الافتراضي: أول صوت لكل مؤلف معروف)")
    p = sub.add_parser(
        "scene-style",
        help="أساليب مشاهد أصلية لقصص عربية (قراءة فقط): "
             "list للكتالوج، وsuggest حتى 3 أساليب مع "
             "ترشيح مبرر، وrecipe وصفة نسخ جاهزة، "
             "وshot-test فحص لقطة قصيرة قبل الإنتاج الكامل")
    ss = p.add_subparsers(dest="scene_style_cmd", required=True, parser_class=ArabicArgumentParser)
    p_ss = ss.add_parser("list", help="كتالوج الأساليب الستة عشر")
    p_ss.add_argument("--tag", default="",
                      help="تصفية بوسم أو نوع أو كلمة مزاج")
    p_ss = ss.add_parser(
        "suggest",
        help="حتى 3 أساليب مرتبة وترشيح واحد مبرر بأثره")
    p_ss.add_argument("--mood", default="",
                      help="مزاج القصة (حزن/أمل/قهر...)")
    p_ss.add_argument("--genre", default="",
                      help="نوع القصة (ظلم/رعب/بر والدين...)")
    p_ss.add_argument("--text", default="",
                      help="نص أو ملخص القصة لمطابقة الوسوم")
    p_ss = ss.add_parser(
        "recipe", help="وصفة نسخ جاهزة: عربي + برومبت إنجليزي")
    p_ss.add_argument("style_id", help="معرّف الأسلوب من list")
    p_ss.add_argument("--scene", default="",
                      help="وصف المشهد/البطل في لحظة الذروة")
    p_ss.add_argument("--kind", choices=["video", "image"],
                      default="video",
                      help="وصفة فيديو (افتراضي) أو صورة")
    p_ss = ss.add_parser(
        "shot-test",
        help="قائمة فحص لقطة اختبار قصيرة قبل الإنتاج الكامل")
    p_ss.add_argument("--style", default="",
                      help="معرّف الأسلوب لإضافة محذوره")
    p_ss.add_argument("--scene", default="",
                      help="وصف اللقطة: البطل والفعل والذروة")
    p_ss.add_argument("--seconds", type=float, default=6,
                      help="مدة لقطة الاختبار (افتراضي 6)")
    p = sub.add_parser("debug-config",
                       help="الإعداد الفعّال ومصدر كل قيمة (قراءة فقط)")
    p.add_argument("--profile", default=None,
                   help="اسم البروفايل: render أو publish أو review")
    p.add_argument("--set", action="append", default=[],
                   metavar="KEY=VALUE",
                   help="تجاوز من سطر الأوامر (مثال: --set effort=high)")
    sub.add_parser("protect",
                   help="فحص حماية المشروع: سلامة + صلاحيات + أسرار + "
                        "نسخة احتياطية (قراءة فقط)")
    p = sub.add_parser("check", help="فحص جودة فيديو قبل النشر (PASS/FAIL)")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--long", action="store_true",
                   help="فيديو طويل أفقي 1280×720 (8–12 دقيقة)")
    p.add_argument("--cut", action="store_true",
                   help="شورت مقطوع من فيديو طويل — المدة 60–100 "
                        "ثانية بدل 50–60 ثانية للعمودي اليومي")
    p.add_argument("--json", action="store_true",
                   default=argparse.SUPPRESS,
                   help="اطبع التقرير JSON بدل النص العربي — "
                        "الافتراضي SUPPRESS حتى لا يمحو قيمة راية "
                        "الجذر --json حين تُمرَّر قبل الأمر")
    p.add_argument("--captions", metavar="DIR",
                   help="مجلد ملفات ASS للكابشنات — دقّق تشكيلها "
                        "العربي مع فحص الفيديو")
    p.add_argument("--avatar-image", metavar="FILE",
                   help="صورة مرجع الأفاتار — قارن نسبة أبعادها "
                        "بنسبة الفيديو (تحذير فقط)")
    p.add_argument("--no-caption-qc", action="store_true",
                   help="تعطيل بوابة بنية الكابشن (فحص الخط "
                        "الزمني لملف .ass/.srt شقيق) — تعطيل "
                        "صريح باختيارك يمرّ معلنًا في التقرير")
    p.add_argument("--quick", action="store_true",
                   help="فحص سريع: الفحوصات الست الأساسية كاملة "
                        "مع تخطي الاستشاري المكلف (إيقاع/جودة "
                        "صوت/تشابه) — الحكم PASS/FAIL صادق")
    p.add_argument("--no-cache", action="store_true",
                   help="عطّل كاش نتيجة الفحص (الافتراضي مفعَّل: "
                        "ملف لم يتغير يرجع فورًا من الكاش)")
    p.add_argument("--samples", action="store_true",
                   help="استخرج عيّنة سلوكية (3 لقطات + معاينة "
                        "3ث) بعد الحكم — بلاها الفحص قراءة فقط")
    p.add_argument("--aspect-policy",
                   choices=["native", "crop", "pad", "rotate"],
                   default="native",
                   help="سياسة نسبة الأبعاد مع --avatar-image "
                        "(الافتراضي: native)")
    p = sub.add_parser("narration-gate",
                       help="فحص ملف سرد WAV قبل الريندر (بوابة السرد)")
    p.add_argument("--wav", required=True, help="ملف السرد WAV")
    p.add_argument("--fail-on", choices=["bad", "warn"], default="bad",
                   help="متى يفشل الأمر: bad (الافتراضي — القطع أو "
                        "القمة أو الهمس أو الضجيج) أو warn (أي تحذير)")
    p = sub.add_parser("manifest",
                       help="ولّد بيان مصدر لفيديو موجود (مصدر يدوي)")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--title", help="عنوان الفيديو (افتراضي: اسم الملف)")
    p.add_argument("--hook", default="", help="هوك الفيديو")
    p.add_argument("--story", default="", help="نص القصة")
    p = sub.add_parser("redub",
                       help="أعد دبلجة فيديو بسرد جديد من مساراته "
                            "المنفصلة (يرفض الفيديو المخلوط بلا stems)")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--narration", required=True,
                   help="ملف السرد الجديد WAV")
    p.add_argument("--music",
                   help="ملف موسيقى اختياري — يُمزج بمستوى موسيقى "
                        "المصدر المقاس (أو الافتراضي بلا stem)")
    p.add_argument("--out", help="ملف الفيديو الناتج (الافتراضي: "
                                 "<الاسم>.redub.mp4 بجانب الأصلي)")
    p = sub.add_parser("avatar-job",
                       help="تحقق من وظيفة أفاتار ناطق (JSON) أو اطبع "
                            "مثالًا أو اعرض ملفات العتاد")
    p.add_argument("--validate", metavar="FILE",
                   help="ملف وظيفة JSON للتحقق منه")
    p.add_argument("--profile",
                   help="ملف عتاد للأعلام (افتراضي: من الوظيفة)")
    p.add_argument("--template", action="store_true",
                   help="اطبع وظيفة مثال JSON")
    p.add_argument("--scene-type",
                   choices=["narration", "dialogue", "singing"],
                   default="narration",
                   help="نوع مشهد المثال (مع --template)")
    p.add_argument("--list-profiles", action="store_true",
                   help="اعرض ملفات العتاد الثلاثة + أعلامها")
    p = sub.add_parser("fix-audio",
                       help="إصلاح فجوات الصمت في فيديو (ضجيج وردي + "
                            "صوت المشاهد الأصلي)")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--scene-audio", action="append", default=[],
                   help="ملف صوت مشهد أصلي (يُكرَّر، تُدمج بالترتيب)")
    p.add_argument("--out", help="ملف الفيديو الناتج (الافتراضي: "
                                 "<الاسم>-fixed.mp4 بجانب الأصلي)")
    p.add_argument("--denoise", action="store_true",
                   help="أزل ضجيج الخلفية بعد الإصلاح (فلتر afftdn)")
    p.add_argument("--loudnorm", action="store_true",
                   help="طبّع الجهارة إلى -16 LUFS بعد الإصلاح (loudnorm)")
    p = sub.add_parser("grade",
                       help="تدرج لوني على فيديو بـpreset جاهز (lut3d)")
    p.add_argument("--video", help="ملف الفيديو mp4 "
                                    "(مطلوب إلا مع --list-presets)")
    p.add_argument("--preset",
                   choices=sorted(lut_grade_lib.PRESETS),
                   help="الـpreset: warm (دافئ ذهبي — هوية الصفحة) أو "
                        "vivid أو cinematic أو soft")
    p.add_argument("--out", help="ملف الفيديو الناتج (الافتراضي: "
                                "<الاسم>-<preset>.mp4 بجانب الأصلي)")
    p.add_argument("--list-presets", action="store_true",
                   help="اطبع الـpresets المتاحة فقط")
    p = sub.add_parser("srt-ass",
                       help="حوّل ملف SRT إلى ASS بنمط subs/ (نفس الخط "
                            "والمحاذاة)")
    p.add_argument("--srt", required=True, help="ملف SRT المصدر")
    p.add_argument("--out", required=True, help="ملف ASS الناتج")
    p.add_argument("--font-size", type=int, default=52,
                   help="حجم الخط في ASS (الافتراضي: 52)")
    p = sub.add_parser("init", help="معالج إعداد تفاعلي — يكتب config.yaml")
    p.add_argument("--page-id", help="معرّف صفحة فيسبوك")
    p.add_argument("--channel-id", help="معرّف قناة يوتيوب")
    p.add_argument("--voice", choices=["piper", "gtts", "supertonic-M1"],
                   help="صوت الراوي: piper (الرجل، الافتراضي) أو gtts أو "
                        "supertonic-M1 (صوت ثانٍ اختياري)")
    p.add_argument("--morning", help="موعد النشر الصباحي HH:MM")
    p.add_argument("--evening", help="موعد النشر المسائي HH:MM")
    p.add_argument("--queue-file", help="ملف طابور القصص")
    p.add_argument("--config",
                   help="مسار config.yaml (الافتراضي: مجلد studio)")
    p.add_argument("--force", action="store_true",
                   help="اكتب فوق config.yaml موجود بلا سؤال")
    p.add_argument("--page-name", help="اسم الصفحة (يُحفظ في identity.page_name)")
    p.add_argument("--logo-file", help="ملف الشعار PNG (يُنسخ إلى assets/qisas-logo-badge.png)")
    p.add_argument("--payment-number", help="رقم الدفع فودافون كاش (11 رقمًا يبدأ بـ 01)")
    p.add_argument("--check-only", action="store_true",
                   help="تحقق من الربط فقط بلا كتابة أي ملف")
    p = sub.add_parser("publish", help="نشر فيديو على فيسبوك ويوتيوب")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--title", required=True, help="عنوان الفيديو")
    p.add_argument("--caption", default="",
                   help="نص الكابشن (تُضاف الهاشتاجات تلقائيًا)")
    p.add_argument("--thumbnail", help="ملف الصورة المصغرة")
    p.add_argument("--platforms", default="facebook,youtube",
                   help="منصات مفصولة بفاصلة — المقبول: facebook, "
                        "youtube, tiktok, instagram (الافتراضي: "
                        "facebook,youtube)؛ وللربط: أمري tiktok-auth "
                        "و instagram-auth")
    p.add_argument("--preflight", action="store_true",
                   help="فحص ما قبل النشر على يوتيوب فقط: صلاحية "
                        "التوكن + إنشاء جلسة رفع قابلة للاستئناف بلا "
                        "إرسال أي بايت من الفيديو وبلا نشر — فإن فشل "
                        "بخطأ SSL (بروكسي الـVM) يطبع رسالة الرفع "
                        "اليدوي من YouTube Studio")
    p.add_argument("--page-id", help="معرّف صفحة فيسبوك (أو من config.yaml)")
    p.add_argument("--schedule",
                   help="موعد النشر المجدول بصيغة YYYY-MM-DD HH:MM "
                        "بتوقيت Africa/Cairo (مثال: 2026-11-23 19:00)؛ "
                        "أو Unix (ثوانٍ) للتوافق مع القديم — للجدولة "
                        "بدل النشر الآن")
    p.add_argument("--privacy", choices=["public", "unlisted", "private"],
                   help="خصوصية يوتيوب (الافتراضي من الإعداد: public)")
    p.add_argument("--tags",
                   help="وسوم يوتيوب مفصولة بفاصلة (الافتراضي: وسوم الصفحة)")
    p.add_argument("--dry-run", action="store_true",
                   help="اطبع الحمولة الدقيقة دون نشر أي شيء")
    p.add_argument("--skip-check", action="store_true",
                   help="تجاوز فحص الجودة المسبق (غير مستحسن)")
    p.add_argument("--skip-caption-check", action="store_true",
                   help="تجاوز فحص امتثال الكابشن (غير مستحسن — "
                        "بوابة المتابعة/التعليق ممنوعة)")
    p.add_argument("--no-caption-qc", action="store_true",
                   help="تعطيل بوابة بنية الكابشن قبل النشر "
                        "(فحص خط زمني لملف .ass/.srt شقيق)")
    p.add_argument("--allow-missing-manifest", action="store_true",
                   help="تجاوز بوابة بيان المصدر لفيديو جديد بلا بيان "
                        "(غير مستحسن — ولّد البيان بأمر manifest أولًا)")
    p.add_argument("--generate-meta", action="store_true",
                   help="ولّد العنوان والوصف والوسوم من نص القصة عبر "
                        "سلسلة LLM (مع بديل محلي بلا شبكة) — القيم "
                        "الصريحة --caption/--tags تغلب المولّدة")
    p.add_argument("--ai-voice", action="store_true",
                   help="ألحق سطر «صوت مولّد بالذكاء الاصطناعي» بالكابشن "
                        "والوصف (إلزامي لفيديوهات Supertonic — يُكتشف "
                        "من بيان الفيديو تلقائيًا أيضًا)")
    p.add_argument("--part", type=int, default=1,
                   help="رقم الجزء لعنوان مولّد (مع --generate-meta، "
                        "افتراضي 1)")
    p.add_argument("--parts", type=int, default=1,
                   help="عدد أجزاء القصة لعنوان مولّد (مع "
                        "--generate-meta، افتراضي 1)")
    p = sub.add_parser("youtube-auth",
                       help="تبادل OAuth ليوتيوب لمرة واحدة (يفتح المتصفح)")
    p.add_argument("--client-secrets",
                   help="ملف client_secrets.json (أو من config.yaml)")
    p.add_argument("--token",
                   help="مسار حفظ التوكن (أو من config.yaml)")
    p = sub.add_parser("youtube-reauth",
                       help="إعادة الموافقة على يوتيوب (التوكن في وضع "
                            "الاختبار ينتهي بعد 7 أيام)")
    p.add_argument("--client-secrets",
                   help="ملف client_secrets.json (أو من config.yaml)")
    p.add_argument("--token",
                   help="مسار حفظ التوكن (أو من config.yaml)")
    p = sub.add_parser("script", help="توليد هوك/كابشن عبر OmniRoute")
    p.add_argument("--story", required=True)
    p.add_argument("--allow-fallback", action="store_true")
    p = sub.add_parser("produce", help="تجهيز أصول مشروع OpenMontage")
    p.add_argument("--project", required=True)
    p.add_argument("--run", dest="run_id")
    p = sub.add_parser("assemble", help="تجميع وتصدير (Concat افتراضيًا)")
    p.add_argument("--run", dest="run_id", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--backend", default="concat",
                   choices=["concat", "headless", "mlt", "openreel"],
                   help="خلفية التجميع: concat (افتراضي) أو headless أو mlt "
                        "أو openreel (أبطأ ~3× بلا GPU)")
    p.add_argument("--grade",
                   choices=sorted(lut_grade_lib.PRESETS) + ["none"],
                   help="تدرج لوني بعد الريندر وقبل الشعار (الافتراضي "
                        "match من الإعدادات؛ none للإيقاف)")
    p.add_argument("--no-watermark", action="store_true",
                   help="تخطَّ شعار الصفحة (الشعار تلقائي افتراضيًا)")
    p.add_argument("--no-title", action="store_true",
                   help="لا تحرق عنوان الهوك في Concat — للقصص التي "
                        "عنوانها هو الهوك نفسه، فيُحرق لاحقًا مرة "
                        "واحدة بـhook-title بدل تضاعفه (جولة v0.1.62)")
    p.add_argument("--cards-dir",
                   help="مجلد بطاقات الاقتباس (ibra/hikma/mawiza) "
                        "لإلحاقها ختامية 3×3 ثوانٍ")
    p.add_argument("--size",
                   help="مقاس الفيديو WxH — الافتراضي 720x1280 (عمودي)؛ "
                        "1280x720 للأفقي (الفيديو الطويل الأسبوعي)")
    p.add_argument("--sfx", action="append",
                   help="مؤثر صوتي عند ثانية معينة بصيغة NAME@SECONDS "
                        "(مثال: whoosh@2.5) — قابل للتكرار")
    p.add_argument("--overlay", action="append",
                   choices=["burn", "grain"],
                   help="طبقة بصرية فوق الفيديو: burn أو grain — "
                        "قابلة للتكرار")
    p.add_argument("--assets-dir",
                   help="مجلد أصول بديل (يتجاوز QISAS_ASSETS_DIR)")
    p = sub.add_parser("clean-audio",
                         help="قص صمت الصوت الخام عبر Auto-Editor "
                              "(أبدًا على السرد النهائي)")
    p.add_argument("--input", required=True, help="ملف الصوت الخام")
    p.add_argument("--out", required=True, help="ملف الصوت النظيف")
    p.add_argument("--threshold", type=float, default=0.02,
                   help="عتبة الصوت للقص (0.02 افتراضيًا)")
    p.add_argument("--margin", type=float, default=0.2,
                   help="هامش حول المقاطع الصاخبة بالثواني (0.2)")
    p.add_argument("--force", action="store_true",
                   help="اسمح بتنظيف ملف سرد نهائي (غير مستحسن)")
    p = sub.add_parser("fx",
                         help="تركيبة MoviePy: Ken Burns + نص عربي متحرك "
                              "(من بيئة .venv-moviepy)")
    p.add_argument("--image", required=True, help="صورة الخلفية")
    p.add_argument("--out", required=True, help="ملف mp4 الناتج")
    p.add_argument("--duration", type=float, default=5.0,
                   help="مدة المقطع بالثواني (5 افتراضيًا)")
    p.add_argument("--text", default=None,
                   help="نص عربي متحرك (اختياري)")
    p.add_argument("--audio", default=None,
                   help="ملف صوت (اختياري)")
    p.add_argument("--zoom-to", type=float, default=1.15,
                   help="التكبير النهائي (1.15 افتراضيًا)")
    p.add_argument("--fontsize", type=int, default=58,
                   help="حجم خط النص (58 افتراضيًا)")
    p = sub.add_parser("karaoke-ass",
                         help="كابشنات كاريوكي كلمة-بكلمة (منطق Capite "
                              "مُعاد تنفيذه — من بيئة .venv-whisper)")
    p.add_argument("--audio", required=True, help="ملف الصوت")
    p.add_argument("--out", required=True, help="ملف ASS الناتج")
    p.add_argument("--model", default="small",
                   help="موديل faster-whisper (small افتراضيًا)")
    p.add_argument("--max-chars", type=int, default=28,
                   help="أقصى حروف في السطر (28 افتراضيًا)")
    p.add_argument("--lang", choices=["ar", "en"], default=None,
                   dest="cmd_lang",
                   help="لغة الكابشن: ar (العربية، الافتراضي — مسار "
                        "الكاريوكي) أو en (الإنجليزية — مسار لاتيني "
                        "LTR). " + EN_VOICE_LICENSE_NOTE)
    p = sub.add_parser("trim",
                         help="قص مقطع بلا إعادة ترميز (تنظيف Veo قبل "
                              "التجميع)")
    p.add_argument("--input", required=True, help="ملف الفيديو")
    p.add_argument("--out", required=True, help="ملف الفيديو المقصوص")
    p.add_argument("--start", type=float, default=0.0,
                   help="زمن البداية بالثواني (0 افتراضيًا)")
    p.add_argument("--end", type=float, default=None,
                   help="زمن النهاية بالثواني")
    p.add_argument("--duration", type=float, default=None,
                   help="مدة القص بالثواني (بديل لـ --end)")
    p.add_argument("--exact", action="store_true",
                   help="قطع دقيق بالإطار بإعادة ترميز (أبطأ)")
    p = sub.add_parser("thumbnail",
                       help="توليد صورة مصغرة 720×1280 (أو 1280×720 مع --long)")
    p.add_argument("--video", help="مسار الفيديو (أو استخدم --run)")
    p.add_argument("--run", dest="run_id",
                   help="معرّف تشغيل سابق — يأخذ الفيديو والهوك منه")
    p.add_argument("--hook", help="نص الهوك الصادم أعلى الصورة")
    p.add_argument("--time", type=float,
                   help="ثانية اللقطة (الافتراضي: 40%% من مدة الفيديو)")
    p.add_argument("--out", help="مسار الصورة (الافتراضي: videos_dir)")
    p.add_argument("--long", action="store_true",
                   help="صورة أفقية 1280×720 للفيديو الطويل")
    p.add_argument("--size",
                   help="مقاس الصورة WxH — يتجاوز --long إن أُعطي")
    p = sub.add_parser("whisper-ass",
                         help="كابشنات ASS من faster-whisper (تجريبي)")
    p.add_argument("--audio", required=True,
                   help="ملف السرد (wav، أو أي صوت عبر ffmpeg)")
    p.add_argument("--out", required=True, help="مسار ملف ASS الناتج")
    p.add_argument("--model", default="small",
                   help="موديل whisper: tiny/base/small (الافتراضي: small)")
    p.add_argument("--max-words", type=int, default=6,
                   help="أقصى كلمات في العبارة (الافتراضي: 6)")
    p.add_argument("--max-gap", type=float, default=0.6,
                   help="فجوة الصمت التي تفصل عبارتين بالثواني (0.6)")
    p.add_argument("--font-size", type=int, default=52,
                   help="حجم الخط في ASS (الافتراضي: 52)")
    p = sub.add_parser("run", help="خط الإنتاج الكامل (أو --demo للتجربة)")
    p.add_argument("--story",
                   help="اسم القصة (غير مطلوب مع --demo)")
    p.add_argument("--project",
                   help="اسم مشروع OpenMontage (غير مطلوب مع --demo)")
    p.add_argument("--out",
                   help="مسار الفيديو الناتج (افتراضي للتجربة: videos_dir)")
    p.add_argument("--demo", action="store_true",
                   help="القصة التجريبية المدمجة — مسار مجاني فقط، "
                        "بلا Veo وبلا مفاتيح")
    p.add_argument("--allow-fallback", action="store_true")
    p.add_argument("--dry-run", action="store_true",
                   help="يطبع الخطوات فقط دون تنفيذ")
    p.add_argument("--backend", default="concat",
                   choices=["concat", "headless", "mlt", "openreel"],
                   help="خلفية التجميع: concat (افتراضي) أو headless أو mlt "
                        "أو openreel (أبطأ ~3× بلا GPU)")
    p.add_argument("--grade",
                   choices=sorted(lut_grade_lib.PRESETS) + ["none"],
                   help="تدرج لوني بعد الريندر وقبل الشعار (الافتراضي "
                        "match من الإعدادات؛ none للإيقاف)")
    p.add_argument("--no-watermark", action="store_true",
                   help="تخطَّ شعار الصفحة (الشعار تلقائي افتراضيًا)")
    p.add_argument("--cards-dir",
                   help="مجلد بطاقات الاقتباس (ibra/hikma/mawiza) "
                        "لإلحاقها ختامية 3×3 ثوانٍ")
    p.add_argument("--size",
                   help="مقاس الفيديو WxH — الافتراضي 720x1280 (عمودي)؛ "
                        "1280x720 للأفقي (الفيديو الطويل الأسبوعي)")
    p.add_argument("--resume",
                   help="استئناف تشغيل منقطع بمعرّفه (run-...) من آخر "
                        "نقطة تفتيش — يُتخطى ما اكتمل ويُعاد ما تبقى فقط")
    p.add_argument("--lang", choices=["ar", "en"], default=None,
                   dest="cmd_lang",
                   help="لغة القصة: ar (العربية، الافتراضي) أو en "
                        "(الإنجليزية). " + EN_VOICE_LICENSE_NOTE)
    p.add_argument("--voice", default=None,
                   help="صوت الراوي: piper (الرجل) أو gtts أو "
                        "supertonic-M1 — أو اسم موديل Piper رجالي من "
                        "السجل (مثال en_US-ryan-medium للإنجليزية)؛ "
                        "وأي اسم غير معروف أو غير ذكوري يُرفض")
    p = sub.add_parser("quick",
                       help="أمر واحد: عنوان قصة ← فيديو قصير كامل "
                            "(بلا أسئلة — بلا نشر تلقائي)")
    p.add_argument("title", help="عنوان القصة (مثال: \"النجار الأمين\")")
    p.add_argument("--out", help="مسار الفيديو الناتج (افتراضي: videos_dir)")
    p.add_argument("--lang", choices=["ar", "en"], default=None,
                   dest="cmd_lang",
                   help="لغة القصة: ar (العربية، الافتراضي) أو en "
                        "(الإنجليزية). " + EN_VOICE_LICENSE_NOTE)
    p.add_argument("--voice", default=None,
                   help="صوت الراوي: piper (الرجل) أو gtts أو "
                        "supertonic-M1 — أو اسم موديل Piper رجالي من "
                        "السجل (مثال en_US-ryan-medium للإنجليزية)؛ "
                        "وأي اسم غير معروف أو غير ذكوري يُرفض")
    p.add_argument("--allow-fallback", action="store_true",
                   help="اسمح بقصة مدمجة من القوالب عند فشل LLM "
                        "(بدونه: يتوقف quick عند الفشل)")
    p.add_argument("--allow-long", action="store_true",
                   help="اسمح بفيديو يتجاوز 60 ثانية (بدونه: يوقف "
                        "حارس الطول الإنتاج بعد الصوت وقبل أي صور)")
    p.add_argument("--dry-run", action="store_true",
                   help="اطبع الخطة فقط دون إنتاج")
    p.add_argument("--publish", action="store_true",
                   help="انشر الفيديو بعد إنتاجه (بدونه: بلا نشر — "
                        "انشر لاحقًا بأمر publish الصريح)")
    # أوامر داخلية صغيرة مسماة بأفعال (google-flow-mcp §6.10 +
    # §8.3.1): أغلفة CLI فوق سجل الأدوات الداخلية في
    # lib/concat_mcp.py — بلا خادم MCP خارجي.
    p = sub.add_parser("generate-clip",
                       help="ابدأ توليد مقطع من برومبت (يرجع job_id فورًا)")
    p.add_argument("--prompt", required=True,
                   help="برومبت المقطع")
    p.add_argument("--aspect", default="9:16",
                   help="نسبة العرض (الافتراضي 9:16)")
    p.add_argument("--duration-seconds", type=int, default=8,
                   help="مدة المقطع بالثواني (الافتراضي 8)")
    p = sub.add_parser("check-job",
                       help="افحص مهمة بالمعرّف مع انتظار حتى 45 ثانية")
    p.add_argument("--job-id", required=True,
                   help="معرّف المهمة")
    p.add_argument("--wait-seconds", type=int, default=45,
                   help="مهلة الانتظار بالثواني (الافتراضي 45)")
    p = sub.add_parser("show-latest",
                       help="اعرض أحدث مخرج (اختياريًا بنوع محدد)")
    p.add_argument("--kind", default=None,
                   help="نوع المخرج (بلاه: أي نوع)")
    p = sub.add_parser("build-storyboard",
                       help="حوّل موجز قصة إلى ستوريبورد لقطات")
    p.add_argument("--brief", required=True,
                   help="موجز القصة")
    p.add_argument("--target-seconds", type=int, default=50,
                   help="المدة المستهدفة بالثواني (الافتراضي 50)")
    p = sub.add_parser("rank-ideas",
                       help="رتّب أفكار قصص من ملف JSON (الأفضل أولًا)")
    p.add_argument("--ideas-file", required=True,
                   help="ملف JSON بقائمة أفكار (كل فكرة قاموس فيه "
                        "title وscores بالمعايير الخمسة)")
    p = sub.add_parser("review-draft",
                       help="راجع مسودة بقرار صريح "
                            "(approve | fix | reject)")
    p.add_argument("--draft-id", required=True,
                   help="معرّف المسودة")
    p.add_argument("--decision", required=True,
                   choices=["approve", "fix", "reject"],
                   help="القرار: approve | fix | reject")
    p.add_argument("--note", default="",
                   help="ملاحظة المراجعة (اختياري)")
    p = sub.add_parser("expand-motion-prompts",
                       help="وسّع موجّهات حركة قصيرة من JSON إلى "
                            "موجّهات مفصلة (أمر صريح — بلا إنتاج)")
    p.add_argument("--prompts", required=True,
                   help="ملف JSON بقائمة موجّهات "
                        "([{\"id\"?, \"prompt\"}])")
    p.add_argument("--out", required=True,
                   help="ملف JSON الناتج بقائمة الموجّهات الموسّعة")
    p = sub.add_parser("seo-check",
                       help="فحص SEO قبل النشر: عنوان + وصف + وسوم "
                            "(خروج 1 عند ملاحظات)")
    p.add_argument("--title", required=True,
                   help="عنوان الفيديو")
    p.add_argument("--description", required=True,
                   help="وصف الفيديو (أول سطرين هما المقتطف الذي "
                        "يراه الباحث)")
    p.add_argument("--tags", required=True,
                   help="وسوم مفصولة بفواصل "
                        "(مثال: \"قصص وعبر،قصص واقعية\")")
    p.add_argument("--story-file",
                   help="ملف نص القصة (اختياري — لاشتقاق "
                        "الاستعلامات وفحص صلة الوسوم)")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير JSON خالصًا")
    p = sub.add_parser("title-lint",
                       help="دقّق عنوانًا ومصغرة كوحدة واحدة (أو رتّب "
                            "عناوين من ملف)")
    p.add_argument("--title",
                   help="عنوان واحد لتدقيقه")
    p.add_argument("--thumb",
                   help="نص المصغرة (اختياري — لا يكرّر العنوان)")
    p.add_argument("--titles-file",
                   help="ملف عناوين (سطر لكل عنوان) لترتيبها "
                        "بالأقل مشكلات")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير JSON خالصًا")
    p = sub.add_parser("hook-score",
                       help="قيّم هوكًا (أو هوكات من ملف) ورتّبها — "
                            "أفضل اثنين مميزان")
    p.add_argument("--hook",
                   help="هوك واحد لتقييمه")
    p.add_argument("--hook-file",
                   help="ملف هوكات (سطر لكل هوك) لتقييمها وترتيبها")
    p.add_argument("--story-file",
                   help="ملف نص القصة (اختياري — لقياس العائد داخل "
                        "المقطع)")
    p.add_argument("--json", action="store_true",
                   help="اطبع اللوحة JSON خالصًا")
    p = sub.add_parser("viral-rank",
                       help="رتّب فيديوهات بمضاعف كل قناة على وسيطها "
                            "الخاص")
    p.add_argument("--videos-file", required=True,
                   help="ملف JSON بقائمة "
                        "[{channel, title, views, url?, duration?}]")
    p.add_argument("--top", type=int, default=5,
                   help="عدد الأوائل المطلوب (الافتراضي 5)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("retention-read",
                       help="اقرأ تصدير احتفاظ Studio (CSV) وشخّص "
                            "أكبر تسرب")
    p.add_argument("--csv", required=True,
                   help="ملف CSV لتصدير الاحتفاظ من YouTube Studio")
    p.add_argument("--duration", type=float, default=None,
                   help="مدة الفيديو بالثواني (اختياري — تُستنتج من "
                        "آخر نقطة)")
    p.add_argument("--transcript",
                   help="ملف نص مكتوب (SRT أو ASS) لطباعة ما كان "
                        "يُقال عند المنحدرات")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("channel-audit",
                       help="دقّق القناة وينتهِ في إصلاح واحد (آخر 10 "
                            "عناوين + هوكات + إيقاع + احتفاظ)")
    p.add_argument("--titles-file", required=True,
                   help="ملف فيه آخر 10 عناوين (عنوان في كل سطر، "
                        "الأحدث أولًا)")
    p.add_argument("--hooks-file",
                   help="ملف فيه الأسطر الأولى لأحدث الفيديوهات "
                        "(سطر لكل فيديو)")
    p.add_argument("--thumb-texts-file",
                   help="ملف فيه نصوص المصغرات (سطر لكل عنوان؛ سطر "
                        "فارغ يعني بلا نص)")
    p.add_argument("--dates-file",
                   help="ملف فيه تواريخ الرفع YYYY-MM-DD (تاريخ في "
                        "كل سطر)")
    p.add_argument("--retention-csv",
                   help="ملف CSV لتصدير الاحتفاظ من YouTube Studio")
    p.add_argument("--duration", type=float, default=None,
                   help="مدة فيديو الاحتفاظ بالثواني (اختياري)")
    p.add_argument("--title",
                   help="عنوان أحدث فيديو لفحص SEO (مع --description "
                        "و--tags)")
    p.add_argument("--description",
                   help="وصف أحدث فيديو لفحص SEO")
    p.add_argument("--tags",
                   help="وسوم أحدث فيديو لفحص SEO (مفصولة بفواصل)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("trend-scout",
                       help="كشّاف ترندات أسبوعي: رتّب فيديوهات عامة "
                            "واقترح إدخالات طابور (بلا كتابة فيه)")
    p.add_argument("--videos-file", required=True,
                   help="ملف JSON بقائمة فيديوهات عامة "
                        "[{channel, title, views?, likes?, saves?, "
                        "shares?, url?, duration?}]")
    p.add_argument("--top-n", type=int, default=5,
                   help="عدد اقتراحات الطابور المطلوبة (الافتراضي 5)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("scene-shorts",
                       help="قصّ فيديو طويل إلى أجزاء مشهدية عمودية "
                            "60–100 ثانية (مشاهد كاملة فقط)")
    p.add_argument("--video", required=True,
                   help="ملف الفيديو الطويل")
    p.add_argument("--scenes-file", required=True,
                   help="ملف JSON بحدود المشاهد "
                        "[{start, end, title?}] بالثواني")
    p.add_argument("--out",
                   help="مجلد الخرج (افتراضي: مجلد فيديو بتاريخ اليوم)")
    p.add_argument("--phrases",
                   help="ملف ASS بعبارات الفيديو الطويل (اختياري — "
                        "لهوك كل جزء وكابشناته)")
    p.add_argument("--full-hook",
                   help="هوك الفيديو الكامل (اختياري — للتقرير)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("tiktok-check",
                       help="افحص شورتًا قبل نشره على TikTok: هوك 3 "
                            "ثوانٍ + كابشن + ترند + خطة أسبوع (خروج 1 "
                            "عند ملاحظات)")
    p.add_argument("--title", required=True,
                   help="عنوان الفيديو")
    p.add_argument("--caption", required=True,
                   help="كابشن النشر")
    p.add_argument("--hook",
                   help="نص الهوك (اختياري — غيابه فشل فحص الهوك)")
    p.add_argument("--moral",
                   help="العبرة (اختياري — تُستنتج من الكابشن إن غابت)")
    p.add_argument("--story-file",
                   help="ملف نص القصة (اختياري)")
    p.add_argument("--queue-file",
                   help="ملف الطابور (اختياري — لفحص خطة الأسبوع)")
    p.add_argument("--needed", type=int, default=7,
                   help="عدد فيديوهات الأسبوع المطلوب (الافتراضي 7)")
    p.add_argument("--trend-keywords",
                   help="كلمات ترند مفصولة بفواصل (اختياري)")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير JSON خالصًا")
    p = sub.add_parser("script-check",
                       help="بوابة سكريبت نصية قبل الإنتاج: هوك + عبرة "
                            "+ سؤال ختامي + مشاهد 5–7 (خروج 1 عند "
                            "ملاحظات)")
    p.add_argument("script",
                   help="ملف سكريبت JSON")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير JSON خالصًا")
    p.add_argument("--timed-phrases",
                   help="ملف JSON بعبارات موقوتة لتقدير المدة")
    p.add_argument("--narration-audio",
                   help="ملف صوت سرد (wav) لتقدير المدة")
    p.add_argument("--narration-wpm", type=float,
                   help="معدل سرد (كلمة/دقيقة) يمرره المشغّل")
    p.add_argument("--narration-duration", type=float,
                   help="مدة سرد مقاسة بالثواني يمررها المشغّل")
    p = sub.add_parser("topic-brief",
                       help="موجز بحث لموضوع قبل الكتابة: أنماط رابحة "
                            "+ هوكات ناجحة + زوايا غير مغطاة")
    p.add_argument("--input",
                   help="ملف JSON واحد {theme, candidates, "
                        "existing_titles}")
    p.add_argument("--theme",
                   help="نص الموضوع")
    p.add_argument("--candidates-file",
                   help="ملف JSON بقائمة مرشحي ترند (صيغة "
                        "trend-scout)")
    p.add_argument("--queue-file",
                   help="ملف الطابور (قراءة فقط — لعناوينه الحالية)")
    p.add_argument("--json", action="store_true",
                   help="اطبع الموجز JSON خالصًا")
    p = sub.add_parser("hook-title",
                       help="عنوان هوك كبير مكتوب أول 3 ثوانٍ على شورت "
                            "جاهز (النطاق الأوسط فقط — قرار 10:09)")
    p.add_argument("--video",
                   help="ملف فيديو الشورت الجاهز")
    p.add_argument("--title", required=True,
                   help="نص الهوك من السكريبت نفسه")
    p.add_argument("--out",
                   help="ملف الخرج (افتراضي: نفس الاسم + -hook-title)")
    p.add_argument("--json", action="store_true",
                   help="اعرض مواصفة العنوان فقط (بلا حرق)")
    p.add_argument("--force", action="store_true",
                   help="طبّق عنوان الهوك رغم وجود عنوان محروق أصلًا "
                        "في الفيديو")
    p = sub.add_parser("subscribe-cta",
                       help="دعوة اشتراك مكتوبة في آخر 3 ثوانٍ على شورت "
                            "جاهز (النطاق الأوسط فقط — جولة يوتيوب "
                            "للربح 2026-11-30)")
    p.add_argument("--video",
                   help="ملف فيديو الشورت الجاهز")
    p.add_argument("--text",
                   help="نص الدعوة (افتراضي: نص الاشتراك القياسي)")
    p.add_argument("--out",
                   help="ملف الخرج (افتراضي: نفس الاسم + -subscribe-cta)")
    p.add_argument("--json", action="store_true",
                   help="اعرض مواصفة الدعوة فقط (بلا حرق)")
    p.add_argument("--force", action="store_true",
                   help="طبّق الدعوة رغم وجود دعوة محروقة أصلًا "
                        "في الفيديو")
    p = sub.add_parser("reliability-report",
                       help="تقرير موثوقية من سجلات تشغيل JSON "
                            "(قراءة/تشخيص فقط)")
    p.add_argument("--runs-json", required=True,
                   help="ملف JSON بقائمة سجلات تشغيل")
    p.add_argument("--window-days", type=int, default=30,
                   help="طول النافذة بالأيام (الافتراضي 30)")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير JSON خالصًا")
    p = sub.add_parser("failure-classify",
                       help="صنّف نص فشل إلى بيئة/كود/خارجي/غير معروف")
    p.add_argument("--text",
                   help="نص الفشل مباشرة (أو --file)")
    p.add_argument("--file",
                   help="ملف فيه نص الفشل (أو --text)")
    p.add_argument("--json", action="store_true",
                   help="اطبع التصنيف JSON خالصًا")
    p = sub.add_parser("incident-probe",
                       help="حقّق في حادثة من سياق JSON جاهز "
                            "(سبب جذري محتمل + فرضيات + أدلة)")
    p.add_argument("--context-json", required=True,
                   help="ملف JSON بسياق الحادثة")
    p.add_argument("--mask", action="store_true",
                   help="أخفِ الاقتباسات ونص الفشل في المخرجات")
    p.add_argument("--mapping-out",
                   help="ملف يُكتب فيه mapping الإخفاء (لا يُطبع أبدًا)")
    p.add_argument("--json", action="store_true",
                   help="اطبع التقرير JSON خالصًا")
    p = sub.add_parser("id-mask",
                       help="أخفِ معرّفات في نص (بريد/هاتف/أرقام طويلة) "
                            "أو أعد إظهارها، أو احجب الأسرار نهائيًا")
    p.add_argument("--text",
                   help="النص مباشرة (أو --file)")
    p.add_argument("--file",
                   help="ملف فيه النص (أو --text)")
    p.add_argument("--mapping-out",
                   help="ملف يُكتب فيه mapping الإخفاء (لا يُطبع أبدًا)")
    p.add_argument("--redact", action="store_true",
                   help="احجب الأسرار نهائيًا (بلا mapping ولا استرجاع)")
    p.add_argument("--unmask", action="store_true",
                   help="أعد إظهار نص مخفي (يحتاج --mapping)")
    p.add_argument("--mapping",
                   help="ملف الـmapping (مع --unmask)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("runbook-check",
                       help="افحص دفتر تشغيل (قراءة فقط — بلا أي إصلاح)")
    p.add_argument("--runbook",
                   help="اسم دفتر مدمج: env-restore أو publish-failure")
    p.add_argument("--runbook-file",
                   help="ملف دفتر JSON (بدل الاسم المدمج)")
    p.add_argument("--root", default=".",
                   help="الجذر الذي يستبدل {root} في المسارات "
                        "(الافتراضي: المجلد الحالي)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("failure-drill",
                       help="درّب على عطل اصطناعي وتحقّق من أن الكشف "
                            "يعمل (افتراضيًا كل الأعطال)")
    p.add_argument("--drill",
                   help="معرّف عطل واحد (أو --all)")
    p.add_argument("--all", action="store_true",
                   help="شغّل كل الأعطال المدمجة (الافتراضي)")
    p.add_argument("--workdir",
                   help="مجلد عمل التدريب (افتراضي: مؤقت يُنظَّف)")
    p.add_argument("--keep", action="store_true",
                   help="احتفظ بمجلد العمل المؤقت بعد التدريب")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("keyword-analyze",
                       help="حلّل كلمة مفتاحية: صعوبة ومنافسة ودرجات SERP")
    p.add_argument("--keyword",
                   help="كلمة واحدة (أو --keywords-json للدفعية)")
    p.add_argument("--metrics-json",
                   help="ملف JSON بمقاييس الكلمة: volume وcompetition "
                        "وgrowth_pct وserp")
    p.add_argument("--keywords-json",
                   help="ملف JSON بقائمة كلمات {keyword, metrics?} "
                        "للتحليل الدفعي")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("content-optimize",
                       help="قيّم محتوى ضد كلمة مفتاحية (درجة 0–100، "
                            "والنطاق الصحي 55–75)")
    p.add_argument("--title", required=True,
                   help="عنوان المحتوى")
    p.add_argument("--keyword", required=True,
                   help="الكلمة المفتاحية المستهدفة")
    p.add_argument("--body-file", required=True,
                   help="ملف فيه نص المحتوى")
    p.add_argument("--description", default="",
                   help="وصف المحتوى (اختياري)")
    p.add_argument("--phrases-json",
                   help="ملف JSON بعبارات موصى بها {phrase, used_by_top}")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("keyword-generate",
                       help="ولّد كلمات مفتاحية ذات صلة من بذرة")
    p.add_argument("--seed", required=True,
                   help="بذرة التوليد (موضوع القصة)")
    p.add_argument("--corpus-json",
                   help="ملف JSON بكلمات ذات صلة {keyword, volume?}")
    p.add_argument("--limit", type=int, default=20,
                   help="عدد النتائج المطلوبة (1–100، الافتراضي 20)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("micro-niche",
                       help="ابحث عن تخصصات دقيقة قليلة المنافسة")
    p.add_argument("--niches-json", required=True,
                   help="ملف JSON بتخصصات {name, keywords} (أو قاموس "
                        "فيه niches ومكتبة library)")
    p.add_argument("--library-json",
                   help="ملف JSON بمكتبة قصصنا {title, topic?} (اختياري)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("page-analyze",
                       help="حلّل صفحة/فيديو (عنوان + وصف + وسوم) "
                            "واقترح تحسينات")
    p.add_argument("--page-json", required=True,
                   help="ملف JSON بالصفحة {title, description, tags, "
                        "url?, duration?, keyword?}")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("fresh-keywords",
                       help="رتّب كلمات رائجة اليوم من بيانات ترند")
    p.add_argument("--trends-json", required=True,
                   help="ملف JSON بترندات {keyword, growth_pct?, "
                        "volume?, date, source?}")
    p.add_argument("--days", type=int, default=7,
                   help="نافذة الحداثة بالأيام (الافتراضي 7)")
    p.add_argument("--today",
                   help="تاريخ مرجعي بصيغة YYYY-MM-DD (افتراضيًا اليوم)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("topical-authority",
                       help="قس سلطة مكتبة القصص الموضوعية وحدّد فجواتها")
    p.add_argument("--library-json", required=True,
                   help="ملف JSON بمكتبة قصصنا {title, topic?}")
    p.add_argument("--topics-json",
                   help="ملف JSON بخريطة مواضيع مخصصة (اختياري)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON خالصًا")
    p = sub.add_parser("request", help="اطلب فيديو بنص عادي — قصة أو موضوع")
    p.add_argument("text", nargs="?",
                   help="نص القصة أو الموضوع (أو استخدم --text-file)")
    p.add_argument("--text-file",
                   help="ملف فيه نص الطلب (بدل الوسيط)")
    p.add_argument("--out", help="مسار الفيديو الناتج")
    p.add_argument("--project",
                   help="اسم مشروع OpenMontage الجاهز (اختياري — بلا "
                        "مشروع تُحفظ القصة في الطابور بحالة queued)")
    p.add_argument("--allow-fallback", action="store_true")
    p.add_argument("--dry-run", action="store_true",
                   help="يطبع الخطة فقط دون حفظ أو إنتاج")
    p = sub.add_parser("long-video",
                       help="فيديو طويل أفقي 1280×720 من عدة قصص (8–12 دقيقة)")
    p.add_argument("--out", required=True,
                   help="مسار الفيديو الطويل الناتج")
    p.add_argument("--title",
                   help="عنوان الفيديو الطويل (أو من ملف الفصول)")
    p.add_argument("--hook",
                   help="هوك المقدمة (الافتراضي: العنوان)")
    p.add_argument("--intro",
                   help="نص سرد المقدمة (الافتراضي: الهوك)")
    p.add_argument("--outro",
                   help="نص سرد الخاتمة (الافتراضي: دعوة اشتراك)")
    p.add_argument("--story", action="append", default=[],
                   help="قصة من الطابور بمشروع OpenMontage جاهز (تُكرَّر)")
    p.add_argument("--project", action="append", default=[],
                   help="اسم مشروع OpenMontage (يُكرَّر)")
    p.add_argument("--run", dest="run_id", action="append", default=[],
                   help="معرّف تشغيل سابق كمصدر فصل (يُكرَّر)")
    p.add_argument("--chapter-dir", action="append", default=[],
                   help="مجلد فصل مُعدّ (يُكرَّر)")
    p.add_argument("--chapter-text", action="append", default=[],
                   help="عنوان فصل نصي (يُكرَّر، مع --text-file)")
    p.add_argument("--text-file", action="append", default=[],
                   help="ملف نص فصل نصي (يُكرَّر، مع --chapter-text)")
    p.add_argument("--cover", action="append", default=[],
                   help="صورة غلاف فصل نصي (تُكرَّر، مع --chapter-text)")
    p.add_argument("--moral", action="append", default=[],
                   help="عبرة فصل نصي (تُكرَّر، مع --chapter-text)")
    p.add_argument("--chapters-file",
                   help="ملف JSON بمواصفات الفصول (يُدمج مع خيارات CLI)")
    p.add_argument("--music",
                   help="ملف موسيقى خلفية (اختياري — تُخفض تلقائيًا)")
    p.add_argument("--auto-week", action="store_true",
                   help="اختر قصص الأسبوع المنشورة من الطابور تلقائيًا "
                        "بدل مصادر فصول يدوية")
    p.add_argument("--since",
                   help="بداية نافذة الأسبوع بصيغة YYYY-MM-DD "
                        "(الافتراضي: قبل 6 أيام) — مع --auto-week")
    p.add_argument("--queue-file",
                   help="ملف طابور بديل (الافتراضي من config.yaml) — "
                        "مع --auto-week")
    p.add_argument("--voice", default=None,
                   help="صوت السرد: piper (الراوي الرجل) أو gtts أو "
                        "supertonic-M1 (صوت ثانٍ اختياري) — أو اسم موديل "
                        "Piper رجالي من السجل (مثال en_US-ryan-medium "
                        "للإنجليزية)؛ والافتراضي من الإعداد "
                        "(narration.voice)؛ وأي اسم غير معروف أو غير "
                        "ذكوري يُرفض")
    p.add_argument("--lang", choices=["ar", "en"], default=None,
                   dest="cmd_lang",
                   help="لغة السرد والكابشن: ar (العربية، الافتراضي) أو "
                        "en (الإنجليزية). " + EN_VOICE_LICENSE_NOTE)
    p.add_argument("--motion", default=long_video.FAST_MOTION_DEFAULT,
                   choices=["clips", "still", "kenburns", "youtube-long"],
                   help="وضع الحركة: still (الافتراضي — صور ثابتة بلا "
                        "تحرك، قرار 2026-12-17)؛ kenburns = حركة Ken Burns "
                        "خفيفة بخيار صريح فقط؛ clips = مقاطع حركة مولّدة من المانيفست "
                        "(--motion-manifest) مع رجوع لصورة ثابتة بلا "
                        "Ken Burns عند غياب المقاطع؛ youtube-long = مثل "
                        "clips لكن الصور الاحتياطية 2.5 ثانية بدل 5 "
                        "(إيقاع قصص يوتيوب الطويلة)؛ still = صور ثابتة "
                        "بلا أي حركة")
    p.add_argument("--improve-motion", action="store_true",
                   help="حسّن الحركة: بدّل صور الفصول بمقاطع مولّدة من "
                        "مانيفست الحركة (--motion-manifest) مع إعادة "
                        "استخدام الإطارات المجمّدة (بلا توليد GPU هنا)")
    p.add_argument("--motion-manifest",
                   help="مسار مانيفست الحركة JSON أو CSV (مع --motion "
                        "clips)")
    p.add_argument("--motion-dir",
                   help="مجلد ملفات mp4 المولّدة (الافتراضي: مجلد ملف "
                        "المانيفست)")
    p.add_argument("--atempo", type=float, default=1.0,
                   help="سرعة السرد (1.0 افتراضيًا؛ 1.25 لإيقاع Kwai)")
    p.add_argument("--no-watermark", action="store_true",
                   help="تخطَّ شعار الصفحة (الشعار تلقائي افتراضيًا)")
    p = sub.add_parser("long-narration",
                       help="سرد طويل مقسّم بصوت Piper (رجل) — نص إلى WAV")
    p.add_argument("--text", help="نص السرد (أو استخدم --text-file)")
    p.add_argument("--text-file", help="ملف نص السرد")
    p.add_argument("--out", required=True, help="ملف WAV الناتج")
    p.add_argument("--gap", type=float, default=0.35,
                   help="فاصل الصمت بين الجمل بالثواني (0.35)")
    p.add_argument("--atempo", type=float, default=1.0,
                   help="سرعة السرد (1.0 افتراضيًا؛ 1.25 لإيقاع Kwai)")
    p.add_argument("--voice", default=None,
                   help="صوت السرد: piper (الراوي الرجل) أو gtts أو "
                        "supertonic-M1 (صوت ثانٍ اختياري) — أو اسم موديل "
                        "Piper رجالي من السجل (مثال en_US-ryan-medium "
                        "للإنجليزية)؛ والافتراضي من الإعداد "
                        "(narration.voice)؛ وأي اسم غير معروف أو غير "
                        "ذكوري يُرفض")
    p.add_argument("--lang", choices=["ar", "en"], default=None,
                   dest="cmd_lang",
                   help="لغة السرد: ar (العربية، الافتراضي) أو en "
                        "(الإنجليزية). " + EN_VOICE_LICENSE_NOTE)
    p = sub.add_parser("audiobook",
                       help="كتاب صوتي: رواية إلى WAV مسوّى لكل فصل "
                            "(Piper رجل افتراضيًا) + manifest.json")
    p.add_argument("--book", required=True,
                   help="ملف كتاب ماركداون، أو مجلد ملفات فصول "
                        "(chapter-*.md)")
    p.add_argument("--out", required=True,
                   help="مجلد الإخراج (chapter-NN.wav + manifest.json "
                        "+ state.json)")
    p.add_argument("--resume", action="store_true",
                   help="استئناف تشغيل سابق (سلوك افتراضي أصلًا؛ "
                        "الفصول المكتملة والمتحقق منها تُتخطى)")
    p.add_argument("--voice", default=None,
                   help="صوت السرد: piper (الراوي الرجل، الافتراضي) "
                        "أو gtts أو supertonic-M1 (صوت ثانٍ اختياري)")
    p = sub.add_parser("quote-cards",
                       help="توليد بطاقات الاقتباس الثلاث 720×1280")
    p.add_argument("--ibra", required=True, help="نص العبرة")
    p.add_argument("--hikma", required=True, help="نص الحكمة")
    p.add_argument("--mawiza", required=True, help="نص الموعظة الدينية")
    p.add_argument("--mawiza-source", default="",
                   help="مصدر الموعظة (مثال: سورة الإسراء: آية 23)")
    p.add_argument("--out-dir", required=True,
                   help="مجلد حفظ البطاقات الثلاث")
    p = sub.add_parser("run-queue",
                         help="دفعة جماعية من ملف الطابور (الجاهز فقط)")
    p.add_argument("--limit", type=int,
                   help="أقصى عدد قصص من بداية الطابور")
    p.add_argument("--continue-on-error", action="store_true",
                   help="أكمل بعد فشل قصة بدل التوقف")
    p.add_argument("--dry-run", action="store_true",
                   help="اطبع القصص وحالتها دون تنفيذ")
    p.add_argument("--allow-fallback", action="store_true",
                   help="اسمح بهوك بديل من السيناريو الجاهز عند فشل "
                        "OmniRoute")
    p = sub.add_parser("analyze-ref",
                         help="تحليل فيديو مرجعي (خاص فقط — بلا إعادة نشر)")
    p.add_argument("--url", required=True,
                   help="رابط فيديو يوتيوب عام")
    p.add_argument("--model", default="small",
                   help="موديل whisper للتفريغ: tiny/base/small "
                        "(الافتراضي: small)")
    p = sub.add_parser("analyze",
                       help="تحليل آخر فيديو منشور بأرقام حقيقية "
                            "(فيسبوك + يوتيوب) واقتراحات تحسين")
    p.add_argument("--page-id",
                   help="معرّف صفحة فيسبوك (أو من config.yaml)")
    p.add_argument("--channel-id",
                   help="معرّف قناة يوتيوب (أو من config.yaml)")
    p.add_argument("--dna", action="store_true",
                   help="تحليل DNA الفيروسي لفيديو واحد (مع --video)")
    p.add_argument("--snapshot", action="store_true",
                   help="أعد قياس DNA لفيديوهات مجموعة التقييم الثابتة "
                        "وقارن بالأساس (انحدار) — بلا --video")
    p.add_argument("--video",
                   help="ملف الفيديو لتحليل DNA (مع --dna)")
    p.add_argument("--hook",
                   help="نص الهوك لدرجة DNA (مع --dna؛ الافتراضي: "
                        "اسم الفيديو)")
    p.add_argument("--subs-dir",
                   help="مجلد ملفات ASS لكثافة الكلمات (مع --dna)")
    p.add_argument("--slug",
                   help="بادئة ملفات ASS لكثافة الكلمات (مع --dna؛ "
                        "الافتراضي: تُشتق من اسم الفيديو)")
    p.add_argument("--story-text",
                   help="ملف نص القصة لمعيار العائد (مع --dna)")
    p.add_argument("--reference",
                   help="ملف فيديو مرجعي محلي (مع --dna) لتحليل DNA "
                        "واقتراح إعادة بناء على نمطه")
    p.add_argument("--story",
                   help="ملف نص قصة عربية جديدة (مع --reference) "
                        "لاقتراح إعادة البناء")
    p.add_argument("--audio-profile", metavar="FILE",
                   help="ملف سرد wav — ملف أداء الصوت يُلحق بتقرير "
                        "DNA (مع --dna فقط؛ وبلا --dna يُتجاهل)")
    p = sub.add_parser("queue", help="إدارة طابور القصص")
    qp = p.add_subparsers(dest="queue_cmd", required=True, parser_class=ArabicArgumentParser)
    ql = qp.add_parser("list", help="عرض قصص الطابور في الانتظار "
                                    "(قراءة فقط)")
    ql.add_argument("--queue-file",
                    help="ملف طابور بديل (الافتراضي من config.yaml "
                         "أو runs/queue.md)")
    ql.add_argument("--limit", type=int,
                    default=queue_lib.DEFAULT_LIST_LIMIT,
                    help="عدد القصص المعروضة (الافتراضي %d، "
                         "و0 = الكل)"
                         % queue_lib.DEFAULT_LIST_LIMIT)
    qa = qp.add_parser("add", help="إضافة قصة جديدة إلى الطابور")
    qa.add_argument("--title", required=True, help="عنوان القصة")
    qa.add_argument("--text-file", required=True,
                    help="ملف نص القصة الكامل")
    qa.add_argument("--parts", type=int, default=1,
                    help="عدد الأجزاء (1 = منشور واحد، الافتراضي)")
    qa.add_argument("--note", help="ملاحظة قصيرة تُلحق بمدخل الطابور")
    qa.add_argument("--queue-file",
                    help="ملف طابور بديل (الافتراضي من config.yaml)")
    qi = qp.add_parser("import",
                       help="استيراد قصة طويلة من ملف نصي — تقسيم "
                            "لأجزاء 50–60 ثانية سردًا")
    qi.add_argument("--file", required=True, help="ملف نص القصة")
    qi.add_argument("--title", required=True, help="عنوان القصة")
    qi.add_argument("--queue-file",
                    help="ملف طابور بديل (الافتراضي من config.yaml)")
    qi.add_argument("--start",
                    help="تاريخ بداية المواعيد المقترحة (YYYY-MM-DD — "
                         "الافتراضي: اليوم)")
    qv = qp.add_parser("validate",
                       help="تحقق بنية ملف الطابور (قراءة فقط)")
    qv.add_argument("--queue-file",
                    help="ملف طابور بديل (الافتراضي من config.yaml)")
    qps = qp.add_parser("publish-status",
                        help="حدّث حالة نشر قصة لمنصة واحدة")
    qps.add_argument("--number", type=int, required=True,
                     help="رقم القصة في الطابور")
    qps.add_argument("--platform", required=True,
                     choices=["facebook", "youtube", "tiktok",
                              "instagram"],
                     help="المنصة")
    qps.add_argument("--status", required=True,
                     choices=["pending", "published", "failed",
                              "skipped"],
                     help="الحالة الجديدة")
    qps.add_argument("--queue-file",
                     help="ملف طابور بديل (الافتراضي من config.yaml)")
    qsum = qp.add_parser("publish-summary",
                         help="ملخص حالات النشر لكل منصة (قراءة فقط)")
    qsum.add_argument("--queue-file",
                      help="ملف طابور بديل (الافتراضي من config.yaml)")
    qpend = qp.add_parser("pending",
                          help="اعرض القصص المعلقة النشر على منصة")
    qpend.add_argument("--platform", required=False, default=None,
                       choices=["facebook", "youtube", "tiktok",
                                "instagram"],
                       help="المنصة — بلاها كل المنصات")
    qpend.add_argument("--queue-file",
                       help="ملف طابور بديل (الافتراضي من config.yaml)")
    p = sub.add_parser("client-run",
                       help="تنفيذ طلب فيديو عميل واحد (client-orders)")
    p.add_argument("--order", required=True, help="رقم الطلب")
    sub.add_parser("process-queue",
                   help="تنفيذ كل طلبات العملاء الجديدة (client-orders)")
    p = sub.add_parser("orders",
                       help="إدارة طلبات العملاء (تأكيد دفع/عرض)")
    op = p.add_subparsers(dest="orders_cmd", required=True, parser_class=ArabicArgumentParser)
    oc = op.add_parser("confirm",
                       help="تأكيد دفع طلب بعد التحقق من التحويل يدويًا")
    oc.add_argument("order_id", help="رقم الطلب (مثال QS-123456)")
    oc.add_argument("--by", default="owner",
                    help="من أكّد الدفع (افتراضي owner)")
    ol = op.add_parser("list",
                       help="عرض الطلبات (اختياريًا بحالة معينة)")
    ol.add_argument("--status", default=None,
                    help="تصفية بحالة (مثال awaiting_payment)")
    ot = op.add_parser("trial",
                       help="حالة التجربة المجانية لعميل (كم فيديو "
                            "مجاني بقي له)")
    ot.add_argument("whatsapp", help="رقم واتساب العميل")
    p = sub.add_parser("ideas", help="مولّد أفكار قصص بأسلوب الصفحة")
    p.add_argument("--count", type=int, default=5,
                   help="عدد الأفكار (افتراضي 5)")
    p.add_argument("--theme", default=None,
                   help="موضوع واحد من بنك المواضيع")
    p.add_argument("--add", type=int, default=None,
                   help="أضف الفكرة بهذا الرقم إلى الطابور")
    p.add_argument("--queue-file", default=None,
                   help="ملف طابور بديل (للاختبار)")
    p = sub.add_parser("daily",
                       help="أمر اليوم الواحد: إنتاج + فحص + مصغرة "
                            "+ نشر + أول تعليق")
    p.add_argument("--slot", choices=["morning", "evening"],
                   default=None,
                   help="موعد اليوم — بلاه حسب وقت اليوم "
                        "(قبل الظهر صباح، وبعده مساء)")
    p.add_argument("--execute", action="store_true",
                   help="تنفيذ حقيقي (بدونه: وضع تجريبي فقط)")
    p.add_argument("--dry-run", action="store_true",
                   help="وضع تجريبي صريح (هو الافتراضي)")
    p.add_argument("--video", default=None,
                   help="فيديو جاهز (مثلًا من Flow) بدل الإنتاج")
    p.add_argument("--moral", default="",
                   help="العبرة لنص أول تعليق والكابشن")
    p.add_argument("--question", default="",
                   help="سؤال مفتوح اختياري لنص أول تعليق "
                        "(صيغة الخيارات المرقمة محذوفة "
                        "2026-12-17 وتُحذف إن مُرّرت)")
    p.add_argument("--queue-file", default=None,
                   help="ملف طابور بديل (للاختبار)")
    p.add_argument("--auto-approve", action="store_true",
                   help="موافقة تلقائية على إنفاق Veo بخطة المشاهد "
                        "(بلا توقف تفاعلي)")
    p.add_argument("--backend", choices=("concat", "headless", "mlt",
                                        "openreel"),
                   default="concat",
                   help="خلفية التجميع عند الإنتاج (الافتراضي Concat) — "
                   "openreel: الوضع التلقائي لـOpenReel")
    p.add_argument("--grade", choices=("match", "warm", "vivid",
                                       "cinematic", "soft", "none"),
                   default=None,
                   help="تدرج لوني بعد الريندر وقبل الشعار (الافتراضي "
                        "match من الإعدادات؛ none للإيقاف)")
    p.add_argument("--ai", dest="use_ai", action="store_true",
                   default=None,
                   help="ولّد هوك وكابشن اليوم عبر studio-ai "
                        "الآن (سياق قناة + كاش + حد جودة، "
                        "fallback يدوي عند الفشل) — في "
                        "التجريبي أيضًا؛ بلا العلم يُولَّدان "
                        "عند --execute فقط")
    p.add_argument("--no-ai", dest="use_ai", action="store_false",
                   help="أوقف هوك وكابشن studio-ai — الهوك "
                        "العنوان والكابشن من العبرة اليدوية")
    p.add_argument("--ai-min-score", type=int, default=None,
                   help="حد جودة هوك/كابشن studio-ai 0–100 "
                        "(افتراضي الإعداد 65؛ دونه fallback)")
    p = sub.add_parser("schedule",
                       help="مراقبة منشور مجدول ونشر أول تعليق عند نشره")
    p.add_argument("--watch", action="store_true",
                   help="راقب المنشور المجدول (الوضع الوحيد حاليًا)")
    p.add_argument("--post-id", required=True,
                   help="معرّف المنشور المجدول (scheduled_post_id من إيصال النشر)")
    p.add_argument("--story", required=True,
                   help="معرّف القصة (slug) — لربط العبرة والسؤال بملف الطابور")
    p.add_argument("--slot", choices=["morning", "evening"],
                   default="morning",
                   help="موعد اليوم (افتراضي الصباح)")
    p.add_argument("--moral", required=True,
                   help="العبرة لنص أول تعليق")
    p.add_argument("--question", required=True,
                   help="السؤال المحيّر لنص أول تعليق")
    p.add_argument("--next-part-time", default=None,
                   help="موعد الجزء التالي (افتراضي «بكرة 7 مساءً»)")
    p.add_argument("--execute", action="store_true",
                   help="تنفيذ حقيقي (بدونه: وضع تجريبي فقط)")
    p = sub.add_parser("batch",
                       help="دفعة جماعية: القصص التالية من الطابور "
                            "في تشغيل واحد (إنتاج + فحص + مصغرة)")
    p.add_argument("--count", type=int, default=1,
                   help="عدد القصص من بداية الطابور (افتراضي 1)")
    p.add_argument("--source", choices=["veo", "openmontage"],
                   default="openmontage",
                   help="مصدر الإنتاج (افتراضي openmontage)")
    p.add_argument("--execute", action="store_true",
                   help="تنفيذ حقيقي (بدونه: وضع تجريبي فقط)")
    p.add_argument("--continue-on-error", action="store_true",
                   help="أكمل بعد فشل قصة بدل التوقف")
    p.add_argument("--queue-file", default=None,
                   help="ملف طابور بديل (للاختبار)")
    p.add_argument("--from-json", default=None,
                   help="ملف JSON لقائمة مهام الدفعة بدل الطابور "
                        "(يتخطى بوابة بنية الطابور)")
    p.add_argument("--no-spend", action="store_true",
                   help="محاكاة الدفعة كاملة بلا أي إنفاق: تقدير "
                        "الرصيد + فحص الكفاية + ما سيُعاد استخدامه "
                        "من الكاش — يرفض مع --execute")
    p.add_argument("--no-cache", action="store_true",
                   help="عطّل إعادة استخدام منتجات الريندر السابقة "
                        "في هذه الدفعة")
    p = sub.add_parser("scene-plan",
                       help="خطة مشاهد Veo مكتوبة لقصة من الطابور "
                            "قبل أي إنفاق (مع فحص السقف)")
    p.add_argument("--story", required=True,
                   help="رقم القصة في الطابور أو جزء من عنوانها")
    p.add_argument("--clips", type=int, default=5,
                   help="عدد المقاطع (افتراضي 5 — كل مقطع Lite 10 وحدات، سقف 50/يوم)")
    p.add_argument("--queue-file", default=None,
                   help="ملف طابور بديل (للاختبار)")
    p.add_argument("--template", default=None,
                   help="قالب قصة جاهز للموجهات عند غياب نص الطابور "
                        "(من story_templates.list_templates)")
    p.add_argument("--hero", default=None,
                   help="بطل القصة لقالب --template (افتراضي: العنوان)")
    p.add_argument("--situation", default=None,
                   help="موقف القصة لقالب --template (افتراضي: أول "
                        "جملة نص أو العنوان)")
    p.add_argument("--moral", default=None,
                   help="عبرة القصة لقالب --template")
    p.add_argument("--template-lang", choices=["ar", "en"], default=None,
                   help="لغة قالب --template: ar (العربية، الافتراضي) "
                        "أو en (الإنجليزية) — بلا هذا الخيار يتبع "
                        "القالب لغة CLI (--lang)")
    p = sub.add_parser("tiktok-auth",
                       help="خطوات ربط TikTok يدويًا + حفظ التوكن")
    p.add_argument("--token", default=None,
                   help="توكن TikTok (يُحفظ بصلاحية 600 ولا يُعرض)")
    p = sub.add_parser("instagram-auth",
                       help="خطوات ربط Instagram يدويًا + حفظ التوكن")
    p.add_argument("--token", default=None,
                   help="توكن Instagram (يُحفظ بصلاحية 600 ولا يُعرض)")
    p = sub.add_parser("tiktok-bundle",
                       help="بناء حزمة رفع TikTok لمهمة متصفح "
                            "(كابشن + خطوات — بلا نشر)")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--title", required=True, help="عنوان الفيديو")
    p.add_argument("--caption", default=None,
                   help="نص القصة للكابشن (افتراضي: العنوان فقط)")
    p.add_argument("--moral", default="",
                   help="العبرة تُلحق بالكابشن بعد «العبرة:»")
    p.add_argument("--next-part", action="store_true",
                   help="ألحق الدعوة اللطيفة للجزء التالي")
    p.add_argument("--next-part-time", default="بكرة 7 مساءً",
                   help="موعد الجزء التالي في الدعوة "
                        "(افتراضي: بكرة 7 مساءً)")
    p.add_argument("--ai-voice", action="store_true",
                   help="ألحق سطر إفصاح «صوت مولّد بالذكاء الاصطناعي»")
    p.add_argument("--out-dir", default=None,
                   help="مجلد الحزمة (افتراضي: videos/tiktok-bundle-<وقت>)")
    p.add_argument("--dry-run", action="store_true",
                   help="اطبع الكابشن والخطوات بلا أي كتابة ملفات")
    p = sub.add_parser("tiktok-long",
                       help="دمج فيديوهين في النسخة الطويلة اليومية "
                            "لـ TikTok (65–110 ث) + حزمة رفع")
    p.add_argument("--video-a", required=True,
                   help="الفيديو الأول (mp4 عمودي 50–60 ث)")
    p.add_argument("--video-b", required=True,
                   help="الفيديو الثاني (mp4 عمودي 50–60 ث)")
    p.add_argument("--title", required=True,
                   help="عنوان القصة (لـ«القصة كاملة»)")
    p.add_argument("--caption", default=None,
                   help="نص القصة للكابشن (افتراضي: العنوان فقط)")
    p.add_argument("--moral", default="",
                   help="العبرة تُلحق بالكابشن بعد «العبرة:»")
    p.add_argument("--part-tags", default=None,
                   help="وسوم الأجزاء المدمجة مفصولة بمسافات "
                        "(مثال: \"#الجزء_الأول #الجزء_الثاني\") — "
                        "تُلحق سطرًا قبل الوسوم الأربعة")
    p.add_argument("--out-dir", default=None,
                   help="مجلد الحزمة (افتراضي: videos/tiktok-long-<وقت>)")
    p.add_argument("--max-seconds", type=float, default=None,
                   help="الحد الأقصى لمدة الناتج (افتراضي: 110 ث)")
    p.add_argument("--dry-run", action="store_true",
                   help="افحص المدخلين واطبع مجموع المدتين بلا دمج")
    p = sub.add_parser("tiktok-status",
                       help="حالة إعداد TikTok: الحساب وطريقة الرفع "
                            "وربط API (قراءة فقط)")
    p = sub.add_parser("ab", help="اختبار A/B: هوكان ومصغرتان "
                                  "لفيديو واحد")
    p.add_argument("--video",
                   help="ملف الفيديو (غير مطلوب مع --eval-set)")
    p.add_argument("--eval-set", action="store_true",
                   help="اختبر هوكات بديلة لكل فيديو في مجموعة التقييم "
                        "الثابتة وقارن بالأساس")
    p.add_argument("--hook-a", default=None, help="هوك النسخة أ")
    p.add_argument("--hook-b", default=None, help="هوك النسخة ب")
    p.add_argument("--title", default=None, help="عنوان الفيديو")
    p.add_argument("--out-dir", default=None,
                   help="مجلد السجلات (افتراضي runs/)")
    p.add_argument("--cost-per-video", type=int, default=0,
                   help="تقدير وحدات Veo لإنتاج كل بديل من جديد "
                        "(افتراضي 0 — نفس الفيديو بلا توليد جديد؛ "
                        "وتوليد جديد كامل = 120)")
    p.add_argument("--variants", type=int, default=3,
                   help="عدد نسخ الهوك (افتراضي 3؛ 2 = السلوك السابق "
                        "بهوكين فقط)")
    p.add_argument("--engine", choices=["fast", "lite"], default="fast",
                   help="محرك Veo لتقدير التكلفة (fast ‏20 وحدة/مقطع "
                        "أو lite ‏10 — بعد تقاعد Fast في 5 ديسمبر "
                        "استخدم lite؛ افتراضي fast)")
    p = sub.add_parser("ab-results",
                       help="قارن مشاهدات نسختي اختبار A/B")
    p.add_argument("--ab-file", default=None,
                   help="ملف سجل ab-*.json (افتراضي: الأحدث)")
    p = sub.add_parser("update",
                       help="جلب آخر إصدار من GitHub وتطبيقه "
                            "(مع نسخة احتياطية)")
    p.add_argument("--dry-run", action="store_true",
                   help="اعرض ما سيتغير بلا كتابة")
    p.add_argument("--repo", default="aalhdydy550-ui/qisas-studio",
                   help="المستودع (افتراضي aalhdydy550-ui/qisas-studio)")
    p.add_argument("--branch", default="main",
                   help="الفرع (افتراضي main)")
    p = sub.add_parser("restore",
                       help="استعادة الإعداد والطابور وطلبات العملاء "
                            "من نسخة backup (أو تراجع من تحديث فاسد)")
    p.add_argument("--backup",
                   help="ملف zip النسخة (من `studio.py backup`) — "
                        "يسترجع الإعداد والطابور وطلبات العملاء فقط")
    p.add_argument("--file",
                   help="ملف zip نسخة «قبل التحديث» (تراجع من "
                        "تحديث فاسد — لا يسترجع ملفات محمية)")
    p.add_argument("--dry-run", action="store_true",
                   help="اعرض خطة الاستعادة دون كتابة (مع --backup)")
    p.add_argument("--yes", action="store_true",
                   help="تجاوز سؤال التأكيد (غير تفاعلي)")
    p = sub.add_parser("backup",
                       help="نسخة احتياطية zip للإعداد والطابور "
                            "والطلبات والسجلات")
    p.add_argument("--out-dir", default=None,
                   help="مجلد النسخ (افتراضي backups/)")
    p.add_argument("--keep", type=int, default=None,
                   help="عدد النسخ المحتفَظ بها (افتراضي 7)")
    p = sub.add_parser("preview",
                       help="صفحة معاينة HTML لفيديو قبل النشر "
                            "(إطارات + صوت + فحص جودة + كابشن)")
    p.add_argument("--video", required=True, help="ملف الفيديو mp4")
    p.add_argument("--caption", help="نص الكابشن")
    p.add_argument("--first-comment", help="نص أول تعليق")
    p.add_argument("--out-dir",
                   help="مجلد حفظ الصفحة (افتراضي: بجانب الفيديو)")
    p.add_argument("--title", help="عنوان الصفحة (افتراضي: اسم الفيديو)")
    p = sub.add_parser("logs",
                       help="آخر التشغيلات من runs/ ونتائجها بالعربي")
    p.add_argument("--today", action="store_true",
                   help="اليوم فقط (الافتراضي)")
    p.add_argument("--all", dest="all_logs", action="store_true",
                   help="كل الأيام بدل اليوم فقط")
    p.add_argument("--limit", type=int, default=20,
                   help="أقصى عدد تشغيلات (افتراضي 20)")
    p = sub.add_parser("jobs",
                       help="سجل المهام الدائم — اعرض مهام الدفعات "
                            "والتشغيلات المسجلة "
                            "(بلا فعل فرعي = list)")
    jp = p.add_subparsers(dest="jobs_cmd", required=False, parser_class=ArabicArgumentParser)
    jl = jp.add_parser("list", help="اعرض المهام (الأحدث أولًا)")
    jl.add_argument("--status", default=None,
                    choices=["running", "done", "failed", "skipped",
                             "reused"],
                    help="تصفية بالحالة")
    jl.add_argument("--story", default=None,
                    help="تصفية برقم/عنوان قصة (مطابقة جزئية)")
    jl.add_argument("--date", default=None,
                    help="تصفية بتاريخ البدء YYYY-MM-DD")
    jl.add_argument("--kind", default=None,
                    choices=["run", "batch", "assemble"],
                    help="تصفية بالنوع")
    jl.add_argument("--limit", type=int, default=20,
                    help="أقصى عدد مهام (افتراضي 20)")
    js = jp.add_parser("show", help="اعرض مهمة واحدة بمعرّفها")
    js.add_argument("job_id", help="معرّف المهمة (مثال job-20261123-...)")
    p = sub.add_parser("reframe",
                       help="أعد تأطير مقطع أفقي إلى عمودي 720×1280 "
                            "(قصّ ذكي بلا تشويه)")
    p.add_argument("--video", required=True, help="ملف الفيديو الأفقي")
    p.add_argument("--out", required=True, help="ملف الفيديو العمودي")
    p.add_argument("--focus-x", type=float, default=0.5,
                   help="نقطة تركيز القصّ 0.0 (يسار) – 1.0 (يمين)، "
                        "افتراضي 0.5 (الوسط)")
    p.add_argument("--safety-margin", type=int, default=0,
                   help="هامش أمان بالبكسلات يمنع ملامسة الحواف "
                        "(افتراضي 0)")
    p = sub.add_parser("shorts-cut",
                       help="قطّع فيديو طويل إلى شورتات عمودية 60–100 "
                            "ثانية (للفيديو الأسبوعي)")
    p.add_argument("--video", required=True,
                   help="ملف الفيديو الطويل (8–12 دقيقة)")
    p.add_argument("--out", default=None,
                   help="مجلد المخرجات (افتراضي: videos/shorts-<وقت>)")
    p.add_argument("--count", type=int, default=3,
                   help="عدد الشورتات (افتراضي 3)")
    p.add_argument("--phrases", default=None,
                   help="ملف ASS بعبارات الفيديو الطويل لتحسين "
                        "الاختيار (اختياري)")
    p.add_argument("--min", type=float, default=None, dest="min_len",
                   help="أدنى مدة شورت بالثواني (افتراضي 60)")
    p.add_argument("--max", type=float, default=None, dest="max_len",
                   help="أقصى مدة شورت بالثواني (افتراضي 100)")
    p = sub.add_parser("balance",
                       help="توقع رصيد Veo بالأيام (مسجَّل لا حي)")
    p.add_argument("--balance", type=int, default=None,
                   help="رصيد حالي بديل (وحدة)")
    p.add_argument("--renew", default=None,
                   help="تاريخ تجديد بديل (YYYY-MM-DD)")
    p.add_argument("--cost-min", type=int, default=None,
                   help="أقل تكلفة فيديو يومي (وحدة)")
    p.add_argument("--cost-max", type=int, default=None,
                   help="أعلى تكلفة فيديو يومي (وحدة)")
    p.add_argument("--record", type=int, default=None,
                   help="سجّل إنفاقًا فعليًا بعد توليد في Flow (وحدة) "
                        "— مع --video")
    p.add_argument("--video", default=None,
                   help="اسم الفيديو للإنفاق المسجَّل (مع --record)")
    p.add_argument("--clips", type=int, default=None,
                   help="عدد مقاطع التوليد (مع --record)")
    p.add_argument("--history", action="store_true",
                   help="اعرض سجل التكاليف المسجَّلة")
    p.add_argument("--cap", type=int, default=None,
                   help="سقف الإنفاق: حد أقصى لوحدات Veo لكل توليد "
                        "(فيديو واحد) — يُحفظ في config.yaml؛ و0 "
                        "يلغي السقف")
    p.add_argument("--set", dest="set_balance", type=int, default=None,
                   help="اضبط الرصيد المسجَّل (وحدة) مع ختم وقت "
                        "التحديث بتوقيت القاهرة الآن")
    # أوامر الموجة ب (جولة v0.1.63): أغلفة رقيقة فوق وحدات الموجة أ.
    p = sub.add_parser("approval", help="مستويات الموافقة: عرض أو ضبط")
    _sp = p.add_subparsers(dest="approval_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("show", help="اعرض مستوى الموافقة والوضع والمنح")
    p = _sp.add_parser("set", help="اضبط مستوى الموافقة أو الوضع")
    p.add_argument("--level",
                   choices=["ask", "edits", "auto", "full", "custom"],
                   help="مستوى الموافقة: ask أو edits أو auto أو full "
                        "أو custom")
    p.add_argument("--mode", choices=["normal", "read-and-draft"],
                   help="وضع التشغيل: normal أو read-and-draft")
    p.add_argument("--custom", action="append", default=[],
                   metavar="ACTION=DECISION",
                   help="قرار فعل في خريطة custom (يُكرَّر، مثال: "
                        "--custom publish=ask)")
    p = _sp.add_parser(
        "guidance",
        help="إرشاد مراجعة لكل دور: عرض، أو ضبط بـ--role و--text "
             "(≤2400 حرف، لا يمنح وصولًا)")
    p.add_argument("--role", help="اسم الدور/الفريق")
    p.add_argument("--text",
                   help="نص الإرشاد (فارغ يمسح؛ بلا --text عرض)")
    p = _sp.add_parser(
        "breaker",
        help="قاطع الرفض المتكرر: status|reset|deny")
    p.add_argument("breaker_cmd", nargs="?", default="status",
                   choices=["status", "reset", "deny"],
                   help="status افتراضي؛ reset تصفير بشري؛ "
                        "deny تسجيل رفض")
    p = _sp.add_parser(
        "parked",
        help="صندوق الأسئلة غير المراقبة: list|resolve")
    _pp = p.add_subparsers(dest="parked_cmd", parser_class=ArabicArgumentParser)
    _pp.add_parser("list", help="اعرض الأسئلة المركونة")
    p = _pp.add_parser("resolve", help="حلّ سؤالًا مركونًا")
    p.add_argument("item_id", help="معرّف البند (ask-0001)")
    p.add_argument("resolution", choices=["approved", "denied"],
                   help="قرار الإنسان")
    p.add_argument("--context",
                   help="سياق الحل الحالي؛ اختلافه عن سياق الركن "
                        "يُبطل البند (stale)")
    p = sub.add_parser("team", help="ملف الفريق الإعلاني: تطبيق/تصدير/فحص")
    _sp = p.add_subparsers(dest="team_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("apply", help="اطبع الخطة ثم طبّق ملف فريق")
    p.add_argument("file", help="ملف team.yaml")
    p.add_argument("--dry-run", action="store_true",
                   help="الخطة فقط بلا أي تغيير")
    p.add_argument("--prune", action="store_true",
                   help="احذف البوتات غير المذكورة في فرق prune: true")
    p = _sp.add_parser("check", help="هل سيتغيّر شيء عند التطبيق؟ "
                                     "(خروج 6 إن نعم)")
    p.add_argument("file", help="ملف team.yaml")
    _sp.add_parser("export", help="صدّر الحالة المحفوظة للفريق")
    p = sub.add_parser("routines", help="سجل وقوعات الروتينات")
    _sp = p.add_subparsers(dest="routines_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("ledger", help="اعرض سطور سجل الوقوعات")
    p.add_argument("--routine", help="فلترة باسم روتين")
    p.add_argument("--state",
                   choices=["ran", "failed", "missed", "skipped",
                            "queued", "running"],
                   help="فلترة بحالة وقوع")
    p.add_argument("--limit", type=int, default=50,
                   help="أقصى سطور (الافتراضي: 50)")
    p = _sp.add_parser("missed", help="لخّص الوقوعات الفائتة")
    p.add_argument("--routine", help="فلترة باسم روتين")
    p.add_argument("--limit", type=int, default=50,
                   help="أقصى سطور (الافتراضي: 50)")
    p = sub.add_parser("check-back", help="متابعة مؤجلة لمرة واحدة")
    _sp = p.add_subparsers(dest="check_back_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("add", help="أضف check-back معلَّقًا")
    p.add_argument("--run-id", required=True, help="معرّف التشغيل")
    p.add_argument("--worker", required=True, help="اسم العامل")
    p.add_argument("--due", help="موعد الاستحقاق بصيغة ISO")
    p.add_argument("--in-minutes", type=int,
                   help="الاستحقاق بعد N دقيقة من الآن")
    p.add_argument("--note", help="ملاحظة قصيرة (≤500 حرف)")
    p = _sp.add_parser("list", help="اسرد check-backs")
    p.add_argument("--run-id", help="فلترة بمعرّف التشغيل")
    p.add_argument("--worker", help="فلترة باسم العامل")
    p.add_argument("--status",
                   choices=["pending", "consumed", "cancelled"],
                   help="فلترة بالحالة")
    p = _sp.add_parser("cancel", help="ألغِ check-back معلَّقًا")
    p.add_argument("--id", required=True, help="معرّف check-back")
    p = sub.add_parser("usage", help="حدود الاستخدام")
    _sp = p.add_subparsers(dest="usage_cmd", required=True, parser_class=ArabicArgumentParser)
    _p = _sp.add_parser("caps", help="حدود الاستخدام: عرض أو ضبط")
    _sp2 = _p.add_subparsers(dest="caps_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp2.add_parser("show", help="اعرض الحدود والمجاميع الجارية")
    p = _sp2.add_parser("set", help="اضبط حدًا أو أكثر (0 يمسح الحد)")
    p.add_argument("--daily-usd", type=float, help="حد الدولار اليومي")
    p.add_argument("--monthly-usd", type=float, help="حد الدولار الشهري")
    p.add_argument("--daily-tokens", type=int, help="حد الرموز اليومي")
    p.add_argument("--monthly-tokens", type=int, help="حد الرموز الشهري")
    p.add_argument("--stops", choices=["unattended", "everything"],
                   help="ما يوقفه الحد: unattended أو everything")
    p = sub.add_parser("models", help="محركات النماذج: قائمة أو صحة")
    _sp = p.add_subparsers(dest="models_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("list", help="اسرد المحركات المسجلة")
    _sp.add_parser("health", help="اعرض صحة كل محرك")
    p = sub.add_parser("round-pack", help="حزم الجولات: تصدير/استيراد/مراجعة")
    _sp = p.add_subparsers(dest="pack_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("export", help="صدّر حزمة جولة إلى ملف .md واحد")
    p.add_argument("--dir", required=True, help="مجلد ملفات الحزمة")
    p.add_argument("--file", action="append", default=[], dest="files",
                   help="ملف نسبي في الحزمة (يُكرَّر)")
    p.add_argument("--name", required=True, help="اسم الحزمة")
    p.add_argument("--version", help="إصدار الحزمة (الافتراضي: إصدار studio)")
    p.add_argument("--change", action="append", default=[],
                   help="سطر تغيير (يُكرَّر)")
    p.add_argument("--test", action="append", default=[],
                   help="سطر اختبار (يُكرَّر)")
    p.add_argument("--out", required=True, help="ملف الحزمة .md الناتج")
    p = _sp.add_parser("import", help="استورد حزمة بعد مراجعتها")
    p.add_argument("--pack", required=True, help="ملف الحزمة .md")
    p.add_argument("--dest", required=True, help="مجلد الاستيراد")
    p.add_argument("--force", action="store_true",
                   help="اسمح باستبدال ملفات موجودة (مع نسخة .previous)")
    p = _sp.add_parser("review", help="راجع حزمة بلا كتابة")
    p.add_argument("--pack", required=True, help="ملف الحزمة .md")
    p = sub.add_parser("handoffs", help="تسليمات المنسّق")
    _sp = p.add_subparsers(dest="handoffs_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("list", help="اسرد التسليمات وحالاتها")
    p.add_argument("--state",
                   choices=["source", "queued", "running", "waiting",
                            "resume", "completed", "failed", "cancelled"],
                   help="فلترة بالحالة")
    p.add_argument("--limit", type=int, default=20,
                   help="أقصى تسليمات (الافتراضي: 20)")
    p = sub.add_parser("keys", help="المفاتيح: كتابة فقط (ع12)")
    _sp = p.add_subparsers(dest="keys_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("set", help="احفظ مفتاحًا بعد اختبار واحد")
    p.add_argument("--name", required=True, help="اسم المفتاح")
    p.add_argument("--provider", help="المزوّد (يُخمَّن من الصيغة إن غاب)")
    p.add_argument("--token-file", required=True,
                   help="ملف يحمل المفتاح (أبدًا --token)")
    p.add_argument("--token", default=None,
                   help="مرفوض دائمًا — استخدم --token-file")
    p = _sp.add_parser("test", help="اختبر مفتاحًا بلا حفظه")
    p.add_argument("--provider", required=True, help="المزوّد")
    p.add_argument("--token-file", required=True,
                   help="ملف يحمل المفتاح (أبدًا --token)")
    p = _sp.add_parser("rotate", help="دوّر مفتاحًا محفوظًا")
    p.add_argument("--name", required=True, help="اسم المفتاح")
    p.add_argument("--token-file", required=True,
                   help="ملف يحمل المفتاح الجديد (أبدًا --token)")
    p.add_argument("--token", default=None,
                   help="مرفوض دائمًا — استخدم --token-file")
    _sp.add_parser("list", help="اسرد المفاتيح (أسماء ووجود فقط)")
    p = sub.add_parser("sentinel", help="فاحص صحة يقرأ فقط (ع14)")
    p.add_argument("--data-dir", help="مجلد البيانات المقروء "
                                      "(الافتراضي: مجلد studio)")
    p.add_argument("--out", help="مجلد كتابة القضايا (يرفض داخل "
                                 "البيانات أو git)")
    p.add_argument("--once", action="store_true",
                   help="فحص واحد (السلوك الحالي دائمًا)")
    p.add_argument("--json", action="store_true",
                   default=argparse.SUPPRESS,
                   help="اطبع الملخص JSON بدل السطور")
    p = sub.add_parser("control", help="سطح تحكم محدود (بند 17)")
    p.add_argument("verb", help="الفعل (قراءة أو تعديل)")
    p.add_argument("--target", help="هدف صريح (إلزامي لأفعال التعديل)")
    p = sub.add_parser("inspect", help="قراءات محدودة: مهام أو تشغيلات")
    _sp = p.add_subparsers(dest="inspect_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("jobs", help="اسرد مهام سجل التشغيل")
    p.add_argument("--status",
                   choices=["running", "done", "failed", "skipped",
                            "reused", "cancelled"],
                   help="فلترة بالحالة")
    p.add_argument("--limit", type=int, default=20,
                   help="أقصى مهام (الافتراضي: 20)")
    _sp.add_parser("runs", help="اسرد مجلدات التشغيل في runs/")
    p = sub.add_parser("read-log", help="اقرأ آخر مدخلات سجل (≤200)")
    p.add_argument("--file", help="ملف السجل (الافتراضي: runs/studio.log)")
    p.add_argument("--limit", type=int, default=200,
                   help="أقصى مدخلات (الافتراضي: 200)")
    p = sub.add_parser("search-log", help="ابحث في سجل (≤100 مطابقة)")
    p.add_argument("--file", help="ملف السجل (الافتراضي: runs/studio.log)")
    p.add_argument("--query", required=True, help="عبارة البحث")
    p.add_argument("--limit", type=int, default=100,
                   help="أقصى مطابقات (الافتراضي: 100)")
    p = sub.add_parser("send-work", help="سجّل تسليمًا جديدًا")
    p.add_argument("--title", required=True, help="عنوان التسليم")
    p.add_argument("--kind", default="run",
                   choices=["run", "batch", "assemble", "schedule"],
                   help="نوع التسليم (الافتراضي: run)")
    p.add_argument("--source", help="تسمية مصدر ع11 "
                                    "(الافتراضي: مصدر سطر الأوامر)")
    p = sub.add_parser("wait-job", help="انتظر مهمة حتى تنتهي")
    p.add_argument("--job-id", required=True, help="معرّف المهمة")
    p.add_argument("--timeout", type=float, default=60,
                   help="مهلة الانتظار بالثواني (الافتراضي: 60)")
    p.add_argument("--poll", type=float, default=2,
                   help="فاصل الاستطلاع بالثواني (الافتراضي: 2)")
    p = sub.add_parser("interrupt-job", help="قاطع مهمة وشجرتها")
    p.add_argument("--job-id", required=True, help="معرّف المهمة")
    p = sub.add_parser("switch-model", help="تحقق من محرك نموذج قبل التبديل")
    p.add_argument("--model", required=True, help="اسم المحرك/النموذج")
    p = sub.add_parser("wait", help="انتظر مهمة مع أحداثها")
    p.add_argument("--job-id", required=True, help="معرّف المهمة")
    p.add_argument("--timeout", type=float, default=60,
                   help="مهلة الانتظار بالثواني (الافتراضي: 60)")
    p.add_argument("--poll", type=float, default=2,
                   help="فاصل الاستطلاع بالثواني (الافتراضي: 2)")
    p.add_argument("--limit", type=int, default=200,
                   help="أقصى أحداث (الافتراضي: 200)")
    p = sub.add_parser("events", help="اقرأ أحداث مهمة")
    p.add_argument("--job-id", required=True, help="معرّف المهمة")
    p.add_argument("--limit", type=int, default=200,
                   help="أقصى أحداث (الافتراضي: 200)")
    p = sub.add_parser("brief", help="الموجز اليومي: عرض أو رفض صف "
                                     "(بلا فعل فرعي = show)")
    _sp = p.add_subparsers(dest="brief_cmd", required=False, parser_class=ArabicArgumentParser)
    _sp.add_parser("show", help="اعرض حالة الموجز")
    p = _sp.add_parser("dismiss", help="ارفض صفًا من الموجز (للمالك فقط)")
    p.add_argument("--row-id", required=True, help="معرّف الصف")
    p.add_argument("--owner", required=True, help="مالك الرفض")
    p.add_argument("--thread-owner", required=True, help="مالك الخيط")
    p = sub.add_parser("workers", help="إيقاف العمال: pause/resume/stop")
    _sp = p.add_subparsers(dest="workers_cmd", required=True, parser_class=ArabicArgumentParser)
    for _verb in ("pause", "resume", "stop"):
        p = _sp.add_parser(_verb, help="عامل: %s" % _verb)
        p.add_argument("--worker", help="اسم العامل")
        p.add_argument("--all", action="store_true",
                       help="طبّق على كل عامل مسجل")
    p = sub.add_parser("export", help="صدّر حزمة تشخيصية لمهمة")
    p.add_argument("--job", required=True, help="معرّف المهمة")
    p.add_argument("--out", required=True, help="مجلد الحزمة الناتج")
    p.add_argument("--force", action="store_true",
                   help="اسمح بمجلد غير فارغ (يحذف فقط ما في manifest)")
    p = sub.add_parser("features", help="مفاتيح المزايا: قائمة أو ضبط")
    _sp = p.add_subparsers(dest="features_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("list", help="اسرد المفاتيح المعروفة وقيمها")
    p = _sp.add_parser("set", help="اضبط مفتاحًا واحدًا (دمج لا استبدال)")
    p.add_argument("--name", required=True, help="اسم المفتاح")
    p.add_argument("--value", required=True,
                   help="القيمة: true/false/عدد/نص")
    p = sub.add_parser("triage", help="فرز تعليقات/رسائل الصفحة")
    _sp = p.add_subparsers(dest="triage_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("inbox", help="افرز عناصر بريد/تعليقات")
    p.add_argument("--file", help="ملف JSON بقائمة {id, text}")
    p.add_argument("--text", help="نص عنصر واحد للفرز")
    p = sub.add_parser("recipe", help="وصفات خطوات متكررة")
    p.add_argument("--dir", help="مجلد الوصفات "
                                 "(الافتراضي: recipes/ في studio)")
    _sp = p.add_subparsers(dest="recipe_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("save", help="احفظ وصفة جديدة")
    p.add_argument("--dir", default=argparse.SUPPRESS,
                   help="مجلد الوصفات (الافتراضي: recipes/ في studio)")
    p.add_argument("--name", required=True, help="اسم الوصفة")
    p.add_argument("--description", default="", help="وصف الوصفة")
    p.add_argument("--step", action="append", default=[],
                   help="خطوة بصيغة «الاسم: الأمر...» (تُكرَّر)")
    p.add_argument("--force", action="store_true",
                   help="اكتب فوق وصفة موجودة بالاسم نفسه")
    p = _sp.add_parser("run", help="نفّذ وصفة بالترتيب بلا نموذج")
    p.add_argument("--dir", default=argparse.SUPPRESS,
                   help="مجلد الوصفات (الافتراضي: recipes/ في studio)")
    p.add_argument("--name", required=True, help="اسم الوصفة")
    p.add_argument("--dry-run", action="store_true",
                   help="اسرد الخطوات المخططة بلا تنفيذ")
    p = _sp.add_parser("list", help="اسرد الوصفات المحفوظة")
    p.add_argument("--dir", default=argparse.SUPPRESS,
                   help="مجلد الوصفات (الافتراضي: recipes/ في studio)")
    p = sub.add_parser("webhook", help="مستقبل webhooks (مطفأ افتراضيًا)")
    _sp = p.add_subparsers(dest="webhook_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("serve", help="شغّل المستقبل على 127.0.0.1:8800")
    p.add_argument("--host", default="127.0.0.1", help="المضيف")
    p.add_argument("--port", type=int, default=8800, help="المنفذ")
    p = _sp.add_parser("token", help="أصدر رمزًا (يُعرض مرة واحدة)")
    p.add_argument("--path", help="مسار ملف التجزئة "
                                  "(الافتراضي: ~/.qisas-studio/"
                                  "webhook-token.json)")
    sub.add_parser("setup", help="إعداد أول تشغيل (مرة واحدة)")
    p = sub.add_parser("router",
                       help="موجّه النماذج (القديم): اختبار توجيه "
                            "واحد يرجع الافتراضي — والموجّه الحالي "
                            "الكامل هو model-router")
    _sp = p.add_subparsers(dest="router_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("test", help="اختبار توجيه واحد (يرجع الافتراضي)")
    p.add_argument("--task", default="اختبار توجيه", help="المهمة")
    p.add_argument("--request", default="", help="الطلب")
    p.add_argument("--default", default="gemini/gemini-3-flash-preview",
                   help="النموذج الافتراضي عند الفشل المفتوح")
    p.add_argument("--role", action="append", default=[],
                   help="دور/نموذج معروض (يُكرَّر)")
    # أوامر جولة CLI-Anything (المرحلتان 2 و4): مخطط الأوامر الآلي
    # وسجل الإضافات — بلا رايات إضافية للمخطط (JSON دائمًا).
    sub.add_parser("schema", help="صدّر مخطط كل الأوامر JSON من المحلل "
                                  "الحي (الأوامر/الأعلام/رموز الخروج)")
    p = sub.add_parser("registry", help="سجل الإضافات: خلفيات/مزودون/"
                                        "قوالب (قائمة/عرض/صحة)")
    _sp = p.add_subparsers(dest="registry_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("list", help="اسرد الإضافات (كل الأصناف أو صنف "
                                    "واحد)")
    p.add_argument("--kind", choices=["backends", "providers", "templates"],
                   help="صنف واحد (الافتراضي: كل الأصناف)")
    p = _sp.add_parser("info", help="اعرض إدخال إضافة واحدة")
    p.add_argument("kind", choices=["backends", "providers", "templates"],
                   help="الصنف")
    p.add_argument("name", help="اسم الإضافة")
    p = _sp.add_parser("health", help="افحص صحة إضافة (أو كل الإضافات)")
    p.add_argument("--kind", choices=["backends", "providers", "templates"],
                   help="صنف واحد (الافتراضي: كل الأصناف)")
    p.add_argument("--name", help="اسم إضافة واحدة (مع --kind)")
    # أوامر جولة CLI-Anything (المرحلة 5): بيانات النشر وقوالب
    # القصص كأوامر رسمية؛ وskillgen (المرحلة 3) لتوليد التوثيق
    # وفحص انحرافه. --lang في templates بـSUPPRESS حتى لا يمحو
    # راية الجذر --lang (نمط doctor/check).
    p = sub.add_parser("publish-meta", help="ولّد بيانات نشر قصة "
                                            "(عنوان/وصف/وسوم)")
    p.add_argument("--story", required=True, help="نص القصة أو عنوانها")
    p.add_argument("--part", type=int, default=1,
                   help="رقم الجزء (الافتراضي: 1)")
    p.add_argument("--parts", type=int, default=1,
                   help="عدد الأجزاء (الافتراضي: 1)")
    p = sub.add_parser("templates", help="قوالب القصص: قائمة/عرض/مخطط")
    _sp = p.add_subparsers(dest="templates_cmd", required=True, parser_class=ArabicArgumentParser)
    p = _sp.add_parser("list", help="اسرد قوالب القصص")
    p.add_argument("--lang", default=argparse.SUPPRESS,
                   choices=["ar", "en"], help="لغة القوالب")
    p = _sp.add_parser("show", help="اعرض قالبًا واحدًا")
    p.add_argument("name", help="اسم القالب")
    p.add_argument("--lang", default=argparse.SUPPRESS,
                   choices=["ar", "en"], help="لغة القوالب")
    p = _sp.add_parser("outline", help="ابنِ مخطط مشاهد من قالب")
    p.add_argument("name", help="اسم القالب")
    p.add_argument("--title", required=True, help="عنوان القصة")
    p.add_argument("--hero", required=True, help="البطل")
    p.add_argument("--situation", required=True, help="الموقف")
    p.add_argument("--moral", help="العبرة")
    p.add_argument("--clips", type=int, default=5,
                   help="عدد المقاطع (الافتراضي: 5 — سقف Lite 50/يوم)")
    p.add_argument("--lang", default=argparse.SUPPRESS,
                   choices=["ar", "en"], help="لغة القوالب")
    p = sub.add_parser("skillgen", help="ولّد مرجع أوامر SKILL.md من "
                                        "المخطط الحي أو افحص انحرافه")
    p.add_argument("--check", action="store_true",
                   help="افحص الانحراف فقط بلا كتابة (خروج 1 عند "
                        "انحراف)")
    p.add_argument("--write", action="store_true",
                   help="اكتب الترويسة وقسم الأوامر المولّد في SKILL.md")
    # أوامر جولة CLI-Anything (المرحلة 6): مجموعات الأوامر
    # وعقد الاختبار وملف القدرات — اكتشاف عبر المخطط الحي.
    p = sub.add_parser("groups", help="مجموعات الأوامر الثماني "
                                      "تغطي الـ212 كلها (اكتشاف "
                                      "عبر المخطط، والتجريبي "
                                      "معلَّم؛ بلا فعل فرعي = list)")
    _sp = p.add_subparsers(dest="groups_cmd", required=False, parser_class=ArabicArgumentParser)
    _sp.add_parser("list", help="اسرد المجموعات الثماني وأوامرها "
                                "الحاضرة في المخطط")
    p = _sp.add_parser("show", help="اعرض أوامر مجموعة واحدة")
    p.add_argument("group", choices=["video", "audio", "publish",
                                     "growth", "ai", "reliability",
                                     "team", "meta"],
                   help="المجموعة")
    p = sub.add_parser("contract", help="عقد اختبار مكشوف: مخطط + "
                                        "مجموعة تقييم + انحراف توثيق "
                                        "+ doctor (بلا المجموعة الكاملة)")
    p.add_argument("--timeout", type=int, default=120,
                   help="مهلة فحص doctor بالثواني (الافتراضي: 120)")
    p = sub.add_parser("capabilities", help="ملف القدرات: حدود "
                                            "التشغيل الهشّة وحالتها")
    _sp = p.add_subparsers(dest="capabilities_cmd", required=True, parser_class=ArabicArgumentParser)
    _sp.add_parser("list", help="اسرد كل القدرات")
    p = _sp.add_parser("show", help="اعرض قدرة واحدة")
    p.add_argument("capability", help="معرّف القدرة")
    _sp.add_parser("check", help="تحقق أن أوامر القدرات موجودة "
                                 "في المخطط")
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
    # أمر غير معروف (تدقيق مستخدم جديد 2026-12-11): argparse يطبع
    # جدار 152 اختيارًا بلا اقتراح؛ رسالة عربية بأقرب الأوامر أولًا.
    # lib.errors (44KB) يُستورد فقط عند أمر غير معروف فعلًا —
    # الفحص الرخيص هنا يطابق مسح unknown_command_message
    # (أول رمز غير راية؛ --lang تستهلك قيمة) فلا يتغير سلوك،
    # لكن version/--help لا يدفعان ثمن الاستيراد (بند UX 7).
    _unknown = None
    _tokens = sys.argv[1:]
    _i = 0
    while _i < len(_tokens):
        _tok = _tokens[_i]
        if _tok in ("-h", "--help", "--version"):
            _i = len(_tokens)
            break
        if _tok == "--lang":
            _i += 2
            continue
        if _tok.startswith("-"):
            _i += 1
            continue
        break
    if _i < len(_tokens) and _tokens[_i] not in sub.choices:
        from lib import errors as _errors_lib
        _unknown = _errors_lib.unknown_command_message(
            sys.argv[1:], list(sub.choices))
    if _unknown:
        print(_unknown, file=sys.stderr)
        return 2
    args = ap.parse_args()
    cfg = load_config()
    # لغة CLI (الجولة v0.1.41): --lang أولًا، ثم LANG/LANGUAGE،
    # ثم مفتاح lang في config.yaml، ثم العربي دائمًا.
    lang = i18n_lib.detect_lang(getattr(args, "lang", None),
                                env=os.environ, config=cfg)
    # لغة الأمر الصريحة (--lang في الأمر نفسه) تغلب لغة CLI العامة.
    eff_lang = i18n_lib.normalize_lang(
        getattr(args, "cmd_lang", None) or lang)
    # خيار --size (في run/assemble): يبدّل مقاس الفيديو لهذا التشغيل
    # فقط دون تعديل config.yaml (الافتراضي 720×1280 عمودي).
    size_arg = getattr(args, "size", None)
    if size_arg:
        try:
            width, height = parse_size(size_arg)
        except ValueError as e:
            print(i18n_lib.t("main_bad_size", lang, e))
            return 2
        cfg["video"]["width"] = width
        cfg["video"]["height"] = height
    # تحقق مبكر من slugs/معرّفات التشغيل القادمة من CLI (منع الخروج من
    # runs/) — قبل أي إنشاء مجلدات. التحقق داخل new_run/run_dir_for يبقى
    # كدفاع ثانٍ للمستدعين البرمجيين (run-queue والاختبارات).
    try:
        if args.cmd == "run" and getattr(args, "story", None):
            validate_run_component(args.story, "اسم القصة")
        elif args.cmd == "produce":
            if getattr(args, "run_id", None):
                validate_run_component(args.run_id, "معرّف التشغيل")
            if getattr(args, "project", None):
                validate_run_component(args.project, "اسم المشروع")
        elif args.cmd in ("assemble", "thumbnail"):
            if getattr(args, "run_id", None):
                validate_run_component(args.run_id, "معرّف التشغيل")
        elif args.cmd == "long-video":
            for slug in getattr(args, "story", []) or []:
                validate_run_component(slug, "اسم القصة")
            for proj in getattr(args, "project", []) or []:
                validate_run_component(proj, "اسم المشروع")
            for run in getattr(args, "run_id", []) or []:
                validate_run_component(run, "معرّف التشغيل")
    except ValueError as e:
        print(i18n_lib.t("main_bad_value", lang, e))
        return 2
    # doctor يقرأ الحالة الخام بلا إصلاح (وظيفته الإبلاغ لا الإصلاح).
    # أوامر القراءة فقط (version) لا تطلق أي استرداد إطلاقًا
    # (إصلاح بطء بدء التشغيل 2026-11-26: version كان يستغرق 323ث).
    if args.cmd != "doctor":
        _ensure_environment(
            read_only=_is_readonly_invocation(args))

    # بوابة الترخيص (جولة v0.1.43): الاستخدام التجاري بعد 30 يومًا
    # من أول تشغيل يحتاج ترخيصًا مدفوعًا (1000 جنيه أفراد / 5000
    # شركات)؛ والاستخدام الشخصي غير التجاري معفى بعلَم
    # --noncommercial؛ وتثبيت صاحب المشروع (owner) معفى دائمًا.
    # الأوامر المعفاة (قراءة/تشخيص/صيانة) لا تبدأ الساعة أبدًا —
    # record_first_run() يُستدعى فقط داخل البوابة، فإن نُسي
    # بقي الاستخدام التجاري مسموحًا للأبد (فشل مفتوح موثَّق).
    if args.cmd in COMMERCIAL_COMMANDS \
            and not getattr(args, "noncommercial", False):
        if not (args.cmd == "run" and getattr(args, "demo", False)):
            license_lib.record_first_run()
            allowed, msg = license_lib.commercial_allowed()
            if not allowed:
                print(msg)
                return 1

    # بوابة النجمة (جولة v0.1.48؛ وأُضيف quick في v0.1.53): الأوامر التسعة في
    # STAR_GATED_COMMANDS فقط — تُتخطى مع --dry-run، وتسري
    # بغض النظر عن --noncommercial (ليست بوابة تجارية).
    # عند الرفض تطبع check_star_gate الرسالة العربية وتخرج 1.
    if args.cmd in STAR_GATED_COMMANDS \
            and not getattr(args, "dry_run", False):
        if not star_gate_lib.check_star_gate():
            return 1

    # تحقق وسائط run — بعد البوابتين عمدًا (جولة v0.1.48):
    # حتى يُقيَّم فحص النجمة ويُطبع تحذير fail-open قبل الخروج
    # برمز 2 عند نقص الوسائط، بدل تجاوز البوابة بصمت.
    # `_out` يُبنى هنا (قبل doctor) لأن تحقق run يحتاجه في وضع
    # --json (المرحلة 1) — وبناؤه قراءة رايات فقط بلا أثر.
    _out = _new_output(args)
    if args.cmd == "run":
        if args.demo and (args.story or args.project):
            return _emit_err(
                _out, i18n_lib.t("main_demo_conflict", lang),
                hint="التجربة بلا --story وبلا --project",
                code=2)
        if not args.demo and not (args.story and args.project and args.out):
            return _emit_err(
                _out, i18n_lib.t("main_run_needs", lang),
                hint="مرّر --story و--project و--out (أو --demo)",
                code=2)

    if args.cmd == "today":
        return cmd_today(cfg, _out)
    if args.cmd == "doctor":
        return cmd_doctor(cfg, fix=args.fix, accounts_flag=args.accounts,
                          llm_flag=args.llm, lang=lang,
                          as_json=bool(getattr(args, "json", False)))
    if args.cmd == "voice-roster":
        return cmd_voice_roster(args, _out)
    if args.cmd == "voice-clone":
        return cmd_voice_clone(args, _out)
    if args.cmd == "local-ai":
        return cmd_local_ai(args, _out)
    if args.cmd == "music-gen":
        return cmd_music_gen(args, _out)
    if args.cmd == "caption-edit":
        return cmd_caption_edit(args, _out)
    if args.cmd == "transcript-edit":
        return cmd_transcript_edit(args, _out)
    if args.cmd == "video-breakdown":
        return cmd_video_breakdown(args, _out)
    if args.cmd == "parity-ledger":
        return cmd_parity_ledger(args, _out)
    if args.cmd == "fleet":
        return cmd_fleet(args, _out)
    if args.cmd == "case-router":
        return cmd_case_router(args, _out)
    if args.cmd == "prompt-bank":
        return cmd_prompt_bank(args, _out)
    if args.cmd == "recycle":
        return cmd_recycle(args, _out)
    if args.cmd == "perf-memory":
        return cmd_perf_memory(args, _out)
    if args.cmd == "growth-kit":
        return cmd_growth_kit(args, _out)
    if args.cmd == "dilemma-votes":
        return cmd_dilemma_votes(args, _out)
    if args.cmd == "scene-style":
        return cmd_scene_style(args, _out)
    # أوامر الموجة ب (جولة v0.1.63) — أغلفة رقيقة فوق وحدات الموجة أ.
    # (`_out` بُني أعلاه قبل تحقق run — انظر هناك.)
    if args.cmd == "approval":
        return cmd_approval(args, _out)
    if args.cmd == "team":
        return cmd_team(cfg, args, _out)
    if args.cmd == "routines":
        return cmd_routines(cfg, args, _out)
    if args.cmd == "check-back":
        return cmd_check_back(cfg, args, _out)
    if args.cmd == "usage":
        return cmd_usage_caps(cfg, args, _out)
    if args.cmd == "models":
        return cmd_models(args, _out)
    if args.cmd == "round-pack":
        return cmd_round_pack(cfg, args, _out)
    if args.cmd == "handoffs":
        return cmd_handoffs(cfg, args, _out)
    if args.cmd == "keys":
        return cmd_keys(args, _out)
    if args.cmd == "sentinel":
        return cmd_sentinel(cfg, args, _out)
    if args.cmd == "control":
        return cmd_control(cfg, args, _out)
    if args.cmd == "inspect":
        return cmd_inspect(cfg, args, _out)
    if args.cmd == "read-log":
        return cmd_read_log(cfg, args, _out)
    if args.cmd == "search-log":
        return cmd_search_log(cfg, args, _out)
    if args.cmd == "send-work":
        return cmd_send_work(cfg, args, _out)
    if args.cmd == "wait-job":
        return cmd_wait_job(cfg, args, _out)
    if args.cmd == "interrupt-job":
        return cmd_interrupt_job(cfg, args, _out)
    if args.cmd == "switch-model":
        return cmd_switch_model(args, _out)
    if args.cmd == "wait":
        return cmd_wait(cfg, args, _out)
    if args.cmd == "events":
        return cmd_events(cfg, args, _out)
    if args.cmd == "brief":
        return cmd_brief(cfg, args, _out)
    if args.cmd == "workers":
        return cmd_workers(cfg, args, _out)
    if args.cmd == "export":
        return cmd_export_job(cfg, args, _out)
    if args.cmd == "features":
        return cmd_features(args, _out)
    if args.cmd == "triage":
        return cmd_triage(cfg, args, _out)
    if args.cmd == "recipe":
        return cmd_recipe(cfg, args, _out)
    if args.cmd == "webhook":
        return cmd_webhook(cfg, args, _out)
    if args.cmd == "setup":
        return cmd_setup(args, _out)
    if args.cmd == "router":
        return cmd_router_test(args, _out)
    if args.cmd == "clip-rank":
        return cmd_clip_rank(args, _out)
    if args.cmd == "round-state":
        return cmd_round_state(args, _out)
    if args.cmd == "caption-templates":
        return cmd_caption_templates(args, _out)
    if args.cmd == "publish-guard":
        return cmd_publish_guard(args, _out)
    if args.cmd == "release-guard":
        return cmd_release_guard(args, _out)
    if args.cmd == "workflow-check":
        return cmd_workflow_check(args, _out)
    if args.cmd == "dep-audit":
        return cmd_dep_audit(args, _out)
    if args.cmd == "apk-audit":
        return cmd_apk_audit(args, _out)
    if args.cmd == "token-pool":
        return cmd_token_pool(args, _out)
    if args.cmd == "relay-kit":
        return cmd_relay_kit(args, _out)
    if args.cmd == "arabic-text":
        return cmd_arabic_text(args, _out)
    if args.cmd == "phoneme-coverage":
        return cmd_phoneme_coverage(args, _out)
    if args.cmd == "tts-serve":
        return cmd_tts_serve(args, _out)
    if args.cmd == "tts-mcp":
        return cmd_tts_mcp(args, _out)
    if args.cmd == "model-router":
        return cmd_model_router(args, _out)
    if args.cmd == "studio-ai":
        return cmd_studio_ai(args, _out)
    if args.cmd == "stock-dashboard":
        return cmd_stock_dashboard(args, _out)
    if args.cmd == "comment-triage":
        return cmd_comment_triage(args, _out)
    if args.cmd == "trend-radar":
        return cmd_trend_radar(args, _out)
    if args.cmd == "caption-qc":
        return cmd_caption_qc(cfg, args, _out)
    if args.cmd == "notify-outbox":
        return cmd_notify_outbox(cfg, args, _out)
    if args.cmd == "quote-video":
        return cmd_quote_video(args, _out)
    if args.cmd == "trend-watch":
        return cmd_trend_watch(args, _out)
    if args.cmd == "yt-research":
        return cmd_yt_research(args, _out)
    if args.cmd == "metrics-board":
        return cmd_metrics_board(args, _out)
    if args.cmd == "board":
        return cmd_board(args, _out)
    if args.cmd == "run-policy":
        return cmd_run_policy(args, _out)
    if args.cmd == "flow-graph":
        return cmd_flow_graph(args, _out)
    if args.cmd == "governance":
        return cmd_governance(args, _out)
    if args.cmd == "boundary":
        return cmd_boundary(args, _out)
    if args.cmd == "routine-guard":
        return cmd_routine_guard(args, _out)
    if args.cmd == "checkin-plan":
        return cmd_checkin_plan(args, _out)
    if args.cmd == "credit-ledger":
        return cmd_credit_ledger(args, _out)
    if args.cmd == "goal-loop":
        return cmd_goal_loop(args, _out)
    if args.cmd == "research-kit":
        return cmd_research_kit(args, _out)
    if args.cmd == "reach-kit":
        return cmd_reach_kit(args, _out)
    if args.cmd == "html-frame":
        return cmd_html_frame(args, _out)
    if args.cmd == "visual-plan":
        return cmd_visual_plan(args, _out)
    if args.cmd == "remake-kit":
        return cmd_remake_kit(args, _out)
    if args.cmd == "take-kit":
        return cmd_take_kit(args, _out)
    if args.cmd == "pipeline-kit":
        return cmd_pipeline_kit(args, _out)
    if args.cmd == "defense-kit":
        return cmd_defense_kit(args, _out)
    if args.cmd == "foss-kit":
        return cmd_foss_kit(args, _out)
    if args.cmd == "saas-kit":
        return cmd_saas_kit(args, _out)
    if args.cmd == "opencode-kit":
        return cmd_opencode_kit(args, _out)
    if args.cmd == "llmfit-kit":
        return cmd_llmfit_kit(args, _out)
    if args.cmd == "rscode-kit":
        return cmd_rscode_kit(args, _out)
    if args.cmd == "web-design-kit":
        return cmd_web_design_kit(args, _out)
    if args.cmd == "persona-video-kit":
        return cmd_persona_video_kit(args, _out)
    if args.cmd == "teach":
        return cmd_teach(args, _out)
    if args.cmd == "agent-ui":
        return cmd_agent_ui(args, _out)
    if args.cmd == "mcp-kit":
        return cmd_mcp_kit(args, _out, parser=ap)
    if args.cmd == "settings":
        return cmd_settings(cfg, args, _out)
    if args.cmd == "transcode":
        return cmd_transcode(args, _out)
    if args.cmd == "compress-output":
        return cmd_compress_output(args, _out)
    if args.cmd == "tools-compact":
        return cmd_tools_compact(args, _out, parser=ap)
    if args.cmd == "context-store":
        return cmd_context_store(args, _out)
    if args.cmd == "puppet":
        return cmd_puppet(args, _out)
    if args.cmd == "stage-gate":
        return cmd_stage_gate(args, _out)
    if args.cmd == "code-graph":
        return cmd_code_graph(args, _out)
    if args.cmd == "ops":
        return cmd_ops(args, _out)
    if args.cmd == "schema":
        # المرحلة 2: المخطط JSON نفسه — بلا Output (JSON دائمًا).
        from lib import command_schema
        print(command_schema.schema_to_json(ap, VERSION))
        return 0
    if args.cmd == "registry":
        # المرحلة 4: سجل الإضافات عبر Output (JSON/بشري).
        from lib import plugin_registry as _registry
        if args.registry_cmd == "list":
            plugins = _registry.list_plugins(args.kind)
            if args.kind:
                lines = ["%s — %s" % (e.get("name"),
                                      e.get("description", ""))
                         for e in plugins]
                _out.result({"kind": args.kind, "plugins": plugins},
                            human_lines=lines)
            else:
                lines = []
                for kind in _registry.KINDS:
                    for e in plugins.get(kind, []):
                        lines.append("%s/%s — %s"
                                     % (kind, e.get("name"),
                                        e.get("description", "")))
                _out.result({"plugins": plugins}, human_lines=lines)
            return 0
        if args.registry_cmd == "info":
            entry = _registry.get_plugin(args.kind, args.name)
            if entry is None:
                return _out.error(
                    "إضافة غير معروفة: %s/%s" % (args.kind, args.name),
                    hint="اسرد المتاح بـ `registry list --kind %s`"
                         % args.kind,
                    code=7)
            _out.result({"kind": args.kind, "plugin": entry},
                        human_lines=["%s: %s" % (k, v)
                                     for k, v in entry.items()])
            return 0
        if args.registry_cmd == "health":
            if args.name and not args.kind:
                return _out.error("--name يحتاج --kind",
                                  hint="مثال: registry health --kind "
                                       "backends --name concat",
                                  code=2)
            if (args.kind and args.name
                    and _registry.get_plugin(args.kind, args.name) is None):
                return _out.error(
                    "إضافة غير معروفة: %s/%s" % (args.kind, args.name),
                    hint="اسرد المتاح بـ `registry list --kind %s`"
                         % args.kind,
                    code=7)
            items = []
            if args.kind and args.name:
                h = _registry.health(args.kind, args.name)
                items.append({"kind": args.kind, "name": args.name, **h})
            elif args.kind:
                for e in _registry.list_plugins(args.kind):
                    h = _registry.health(args.kind, e["name"])
                    items.append({"kind": args.kind,
                                  "name": e["name"], **h})
            else:
                for kind in _registry.KINDS:
                    for e in _registry.list_plugins(kind):
                        h = _registry.health(kind, e["name"])
                        items.append({"kind": kind,
                                      "name": e["name"], **h})
            all_ok = all(i["ok"] for i in items)
            _out.result({"ok": all_ok, "health": items},
                        human_lines=[
                            "%s/%s: %s — %s"
                            % (i["kind"], i["name"],
                               "سليم" if i["ok"] else "معطوب",
                               i["detail"])
                            for i in items])
            return 0 if all_ok else 1
        return 2
    if args.cmd == "publish-meta":
        # المرحلة 5: بيانات نشر قصة كأمر رسمي (فوق
        # lib/publish_meta.py عبر معالج W5).
        from lib import cli_meta_commands as _meta
        def _meta_chat(prompt):
            text, _via, _model = _llm_chat(
                cfg, prompt, max_tokens=300, temperature=0.7)
            return text
        return _meta.cmd_publish_meta(
            args.story, part=args.part, parts=args.parts, out=_out,
            chat_fn=_meta_chat)
    if args.cmd == "templates":
        # المرحلة 5: قوالب القصص كأمر رسمي (فوق
        # lib/story_templates.py عبر معالج W5).
        from lib import cli_meta_commands as _meta
        _tlang = getattr(args, "lang", "ar")
        if args.templates_cmd == "list":
            return _meta.cmd_templates("list", lang=_tlang, out=_out)
        if args.templates_cmd == "show":
            return _meta.cmd_templates("show", name=args.name,
                                      lang=_tlang, out=_out)
        if args.templates_cmd == "outline":
            return _meta.cmd_templates(
                "outline", name=args.name, lang=_tlang, out=_out,
                title=args.title, hero=args.hero,
                situation=args.situation, moral=args.moral,
                clips=args.clips)
        return 2
    if args.cmd == "skillgen":
        # المرحلة 3: توليد توثيق SKILL.md من المخطط الحي، أو
        # فحص انحرافه (الكتابة فقط مع --write).
        from lib import command_schema
        schema = command_schema.export_schema(ap, VERSION)
        skill_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "docs", "skill", "SKILL.md")
        if args.write:
            changed, report = _skillgen_write(skill_path, schema,
                                              VERSION)
            _out.result({"written": changed, "ok": report["ok"],
                         "missing": report["missing"],
                         "extra": report["extra"],
                         "version": report["version"],
                         "documented_version":
                             report["documented_version"],
                         "version_ok": report["version_ok"]},
                        human_lines=[
                            "كُتب قسم الأوامر المولّد في SKILL.md"
                            if changed else
                            "SKILL.md محدّث أصلًا — بلا تغيير",
                            "ناقص: %s" % (", ".join(report["missing"])
                                         or "لا شيء"),
                            "زائد: %s" % (", ".join(report["extra"])
                                         or "لا شيء")])
            return 0
        from lib import skillgen as _skillgen
        with open(skill_path, encoding="utf-8") as f:
            skill_text = f.read()
        report = _skillgen.drift_report(schema, skill_text)
        _out.result({"ok": report["ok"], "missing": report["missing"],
                     "extra": report["extra"],
                     "version": report["version"],
                     "documented_version":
                         report["documented_version"],
                     "version_ok": report["version_ok"]},
                    human_lines=[
                        "الانحراف: %s" % ("لا يوجد" if report["ok"]
                                         else "موجود"),
                        "ناقص: %s" % (", ".join(report["missing"])
                                     or "لا شيء"),
                        "زائد: %s" % (", ".join(report["extra"])
                                     or "لا شيء"),
                        "النسخة الموثقة: %s (الحالية %s)" % (
                            report["documented_version"] or "غائبة",
                            report["version"] or "؟")])
        return 0 if report["ok"] else 1
    if args.cmd == "groups":
        # المرحلة 6: مجموعات الأوامر كاكتشاف عبر المخطط الحي —
        # الأسماء القديمة تبقى مسارات تنفيذ كما هي.
        from lib import command_groups as _groups
        from lib import command_schema
        schema = command_schema.export_schema(ap, VERSION)
        detailed = _groups.list_groups_detailed(schema)
        if args.groups_cmd in (None, "list"):
            lines = ["%s: %s" % (
                name, ", ".join(c["display"] for c in cmds) or "—")
                for name, cmds in detailed.items()]
            _out.result({"groups": detailed}, human_lines=lines)
            return 0
        if args.groups_cmd == "show":
            cmds = detailed.get(args.group) or []
            _out.result({"group": args.group, "commands": cmds},
                        human_lines=["%s: %s" % (
                            args.group,
                            ", ".join(c["display"] for c in cmds)
                            or "—")])
            return 0
        return 2
    if args.cmd == "contract":
        # المرحلة 6: عقد اختبار مكشوف — مخطط + مجموعة تقييم +
        # انحراف توثيق + doctor (بلا تشغيل المجموعة الكاملة).
        from lib import command_schema
        from lib import test_contract as _contract
        schema = command_schema.export_schema(ap, VERSION)
        skill_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "docs", "skill", "SKILL.md")
        with open(skill_path, encoding="utf-8") as f:
            skill_text = f.read()
        report = _contract.run_contract_checks(
            schema, skill_text, timeout=args.timeout)
        lines = ["العقد: %s" % ("سليم" if report["ok"] else "معطوب")]
        for name, check in report["checks"].items():
            lines.append("%s: %s — %s"
                         % (name,
                            "سليم" if check.get("ok") else "معطوب",
                            check.get("detail", "")))
        _out.result({"ok": report["ok"], "checks": report["checks"]},
                    human_lines=lines)
        return 0 if report["ok"] else 1
    if args.cmd == "capabilities":
        # المرحلة 6: ملف القدرات — حدود التشغيل الهشّة وحالتها.
        from lib import capabilities as _caps
        if args.capabilities_cmd == "list":
            caps = _caps.list_capabilities()
            lines = ["%s — %s (%s)" % (c["id"], c["status"],
                                       c.get("command") or "بلا أمر")
                     for c in caps]
            _out.result({"capabilities": caps}, human_lines=lines)
            return 0
        if args.capabilities_cmd == "show":
            entry = _caps.get_capability(args.capability)
            if entry is None:
                return _out.error(
                    "قدرة غير معروفة: %s" % args.capability,
                    hint="اسرد المتاح بـ `capabilities list`",
                    code=7)
            _out.result({"capability": entry},
                        human_lines=["%s: %s" % (k, v)
                                     for k, v in entry.items()])
            return 0
        if args.capabilities_cmd == "check":
            from lib import command_schema
            schema = command_schema.export_schema(ap, VERSION)
            report = _caps.check_commands(schema)
            lines = ["أوامر القدرات: %s"
                     % ("كلها موجودة" if report["ok"]
                        else "ناقص: %s" % ", ".join(
                            "%s (%s)" % (m["id"], m["command"])
                            for m in report["missing"]))]
            _out.result({"ok": report["ok"],
                         "missing": report["missing"]},
                        human_lines=lines)
            return 0 if report["ok"] else 1
        return 2
    if args.cmd == "llm-status":
        return cmd_llm_status(cfg, lang=lang)
    if args.cmd == "debug-config":
        return cmd_debug_config(args.profile, args.set)
    if args.cmd == "protect":
        return cmd_protect(cfg)
    if args.cmd == "manifest":
        return cmd_manifest(cfg, args.video, title=args.title,
                            hook=args.hook, story=args.story)
    if args.cmd == "redub":
        return cmd_redub(cfg, args.video, args.narration,
                         music=args.music, out_path=args.out)
    if args.cmd == "avatar-job":
        return cmd_avatar_job(cfg, args)
    if args.cmd == "check":
        with _json_capture(_out):
            return cmd_check(cfg, args.video, long_mode=args.long,
                             cut_mode=args.cut,
                             as_json=bool(getattr(args, "json", False)),
                             captions_dir=args.captions,
                             avatar_image=args.avatar_image,
                             aspect_policy=args.aspect_policy,
                             caption_qc=not args.no_caption_qc,
                             quick=args.quick,
                             use_cache=not args.no_cache,
                             samples=args.samples,
                             out=_out)
    if args.cmd == "narration-gate":
        return cmd_narration_gate(args.wav, fail_on=args.fail_on)
    if args.cmd == "fix-audio":
        return cmd_fix_audio(cfg, args.video,
                             scene_audio=args.scene_audio or None,
                             out_path=args.out,
                             denoise=args.denoise,
                             loudnorm=args.loudnorm)
    if args.cmd == "grade":
        if not args.list_presets and not args.video:
            print("لازم --video (أو --list-presets لعرض المتاح)")
            return 2
        if not args.list_presets and not args.preset:
            print("لازم --preset (أو --list-presets لعرض المتاح)")
            return 2
        return cmd_grade(cfg, args.video, args.preset,
                         out_path=args.out,
                         list_presets=args.list_presets)
    if args.cmd == "srt-ass":
        return cmd_srt_ass(cfg, args.srt, args.out,
                           font_size=args.font_size)
    if args.cmd == "init":
        return cmd_init(cfg, args)
    if args.cmd == "status":
        return cmd_status(cfg, lang=lang,
                          as_json=bool(getattr(args, "json", False)))
    if args.cmd == "script":
        with _json_capture(_out):
            run_dir = None
            result, info = cmd_script(cfg, args.story, args.allow_fallback,
                                      run_dir, lang=lang)
            if result:
                return _emit_ok(_out, {"script": result})
            return _emit_err(
                _out, "فشل توليد السيناريو: %s" % info.get("error", ""),
                hint="أعد المحاولة (أو اسمح بالبديل بـ --allow-fallback)",
                code=1, human=False)
    if args.cmd == "produce":
        with _json_capture(_out):
            runs_dir = expand(cfg["paths"]["runs_dir"])
            if args.run_id:
                run_dir = run_dir_for(runs_dir, args.run_id)
                os.makedirs(run_dir, exist_ok=True)
            else:
                _, run_dir = new_run(runs_dir, args.project)
            try:
                manifest = cmd_produce(cfg, args.project, run_dir)
            except openmontage_stage.StageError as e:
                return _emit_err(_out, "فشل التجهيز: %s" % e,
                                 hint="تأكد من وجود المشروع في "
                                      "OpenMontage وسلامة أصوله",
                                 code=1)
            except Exception as e:
                return _emit_err(
                    _out, "فشل التجهيز بخطأ غير متوقع: %s" % e,
                    hint="راجع سجل التشغيل في runs/",
                    code=1)
            return _emit_ok(_out, {"run_dir": run_dir,
                                   "manifest": manifest},
                            human="مجلد التشغيل: %s" % run_dir)
    if args.cmd == "assemble":
        with _json_capture(_out):
            runs_dir = expand(cfg["paths"]["runs_dir"])
            run_dir = run_dir_for(runs_dir, args.run_id)
            script_path = os.path.join(run_dir, "script-ai.json")
            if not os.path.isfile(script_path):
                return _emit_err(
                    _out, "لا يوجد تشغيل بهذا المعرّف أو لم يُولَّد "
                          "سيناريو له: %s" % run_dir,
                    hint="شغّل `python3 studio.py script --story ...` "
                         "أولًا أو تحقق من --run",
                    code=1)
            try:
                with open(script_path, encoding="utf-8") as f:
                    title = json.load(f)["title"]
            except (ValueError, KeyError) as e:
                return _emit_err(
                    _out, "ملف السيناريو تالف أو بلا عنوان (%s): %s"
                          % (script_path, e),
                    hint="أعد توليد السيناريو",
                    code=1)
            if not title:
                return _emit_err(
                    _out, "عنوان السيناريو فارغ في %s — أعد توليد "
                          "السيناريو أولًا" % script_path,
                    hint="أعد توليد السيناريو",
                    code=1)
            try:
                if args.backend == "headless":
                    cmd_assemble_headless(cfg, run_dir, title, expand(args.out),
                                          not args.no_watermark,
                                          expand(args.cards_dir)
                                          if args.cards_dir else None,
                                          args.grade)
                elif args.backend == "mlt":
                    cmd_assemble_mlt(cfg, run_dir, title, expand(args.out),
                                     not args.no_watermark,
                                     expand(args.cards_dir)
                                     if args.cards_dir else None,
                                     args.grade)
                elif args.backend == "openreel":
                    cmd_assemble_openreel(cfg, run_dir, title,
                                          expand(args.out),
                                          not args.no_watermark,
                                          expand(args.cards_dir)
                                          if args.cards_dir else None,
                                          args.grade)
                else:
                    sfx_events = []
                    for spec in args.sfx or []:
                        if "@" not in spec:
                            return _emit_err(
                                _out, "صيغة --sfx خاطئة: %s — الصيغة "
                                      "NAME@SECONDS (مثال: whoosh@2.5)"
                                      % spec,
                                hint="الصيغة NAME@SECONDS (مثال: "
                                     "whoosh@2.5)",
                                code=2)
                        name, _, at = spec.rpartition("@")
                        try:
                            seconds = float(at)
                        except ValueError:
                            return _emit_err(
                                _out, "صيغة --sfx خاطئة: %s — الزمن "
                                      "يجب أن يكون رقمًا بالثواني "
                                      "(مثال: whoosh@2.5)" % spec,
                                hint="الصيغة NAME@SECONDS (مثال: "
                                     "whoosh@2.5)",
                                code=2)
                        if not name or seconds < 0:
                            return _emit_err(
                                _out, "صيغة --sfx خاطئة: %s — الاسم "
                                      "فارغ أو الزمن سالب "
                                      "(مثال: whoosh@2.5)" % spec,
                                hint="الصيغة NAME@SECONDS (مثال: "
                                     "whoosh@2.5)",
                                code=2)
                        sfx_events.append((name, seconds))
                    cmd_assemble(cfg, run_dir, title, expand(args.out),
                                 not args.no_watermark,
                                 expand(args.cards_dir)
                                 if args.cards_dir else None,
                                 args.grade,
                                 sfx_events=sfx_events,
                                 overlays=args.overlay,
                                 assets_dir=expand(args.assets_dir)
                                 if args.assets_dir else None,
                                 no_title=args.no_title)
            except concat_mcp.ConcatError as e:
                _print_translated("فشل التجميع", e, "assemble")
                return _emit_err(
                    _out, "%s: %s" % (i18n_lib.translate_prefix(
                        "فشل التجميع", lang), e),
                    hint="راجع سجل التشغيل في runs/",
                    code=1, human=False)
            except headless_stage.HeadlessError as e:
                return _emit_err(
                    _out, "فشل التجميع عبر headless-editor: %s" % e,
                    hint="تأكد من توفر headless-editor",
                    code=1)
            except mlt_stage.MltError as e:
                return _emit_err(
                    _out, "فشل التجميع عبر MLT/melt: %s" % e,
                    hint="تأكد من توفر melt (راجع ensure-env.sh)",
                    code=1)
            except openreel_lib.OpenReelError as e:
                return _emit_err(
                    _out, "فشل التجميع عبر OpenReel: %s" % e,
                    hint="تأكد من توفر OpenReel",
                    code=1)
            except lut_grade_lib.LutError as e:
                return _emit_err(
                    _out, "فشل التدرج اللوني: %s" % e,
                    hint="راجع اسم الـpreset وملف الـLUT",
                    code=1)
            except watermark.WatermarkError as e:
                return _emit_err(
                    _out, "فشل الإنهاء (شعار/بطاقات): %s" % e,
                    hint="راجع إعداد الشعار والخط",
                    code=1)
            return _emit_ok(_out, {"video": expand(args.out),
                                   "backend": args.backend,
                                   "run_id": args.run_id})
    if args.cmd == "clean-audio":
        try:
            cmd_clean_audio(cfg, expand(args.input), expand(args.out),
                            args.threshold, args.margin, args.force)
        except autoedit.AutoEditError as e:
            print("فشل تنظيف الصوت: %s" % e)
            return 1
        return 0
    if args.cmd == "fx":
        try:
            cmd_fx(cfg, expand(args.image), expand(args.out),
                   args.duration, args.text, args.audio,
                   args.zoom_to, args.fontsize)
        except moviepy_fx.MoviePyFxError as e:
            print("فشل التركيب: %s" % e)
            return 1
        return 0
    if args.cmd == "karaoke-ass":
        try:
            cmd_karaoke_ass(cfg, expand(args.audio), expand(args.out),
                            args.model, args.max_chars, lang=eff_lang)
        except capite_captions.CapiteError as e:
            print("فشل توليد الكاريوكي: %s" % e)
            return 1
        except latin_captions.LatinCaptionError as e:
            print("فشل توليد الكابشن اللاتيني: %s" % e)
            return 1
        except whisper_captions.WhisperError as e:
            print("فشل النسخ: %s" % e)
            return 1
        return 0
    if args.cmd == "trim":
        try:
            cmd_trim(cfg, expand(args.input), expand(args.out),
                     args.start, args.end, args.duration, args.exact)
        except trim.TrimError as e:
            print("فشل القص: %s" % e)
            return 1
        return 0
    if args.cmd == "thumbnail":
        runs_dir = expand(cfg["paths"]["runs_dir"])
        video_path, hook = args.video, args.hook
        if args.run_id:
            run_dir = run_dir_for(runs_dir, args.run_id)
            log_path = os.path.join(run_dir, "run-log.json")
            script_path = os.path.join(run_dir, "script-ai.json")
            if not os.path.isdir(run_dir):
                print("لا يوجد تشغيل بهذا المعرّف: %s" % run_dir)
                return 1
            try:
                with open(log_path, encoding="utf-8") as f:
                    video_path = (json.load(f)["steps"]["assemble"]
                                  ["output"])
            except (OSError, ValueError, KeyError) as e:
                print("تعذر قراءة مسار الفيديو من سجل التشغيل (%s)" % e)
                return 1
            if not hook:
                try:
                    with open(script_path, encoding="utf-8") as f:
                        hook = json.load(f)["title"]
                except (OSError, ValueError, KeyError) as e:
                    print("تعذر قراءة الهوك من السيناريو (%s)" % e)
                    return 1
        if not video_path or not hook:
            print("لازم --video و--hook، أو --run لتشغيل سابق")
            return 1
        if not args.out:
            base = os.path.splitext(os.path.basename(video_path))[0]
            suffix = ("-long-thumbnail.jpg" if args.long
                      else "-thumbnail.jpg")
            out_path = os.path.join(expand(cfg["paths"]["videos_dir"]),
                                    base + suffix)
        else:
            out_path = expand(args.out)
        width, height = thumbnail.WIDTH, thumbnail.HEIGHT
        fontsize, margin_v, max_chars = (thumbnail.FONTSIZE,
                                         thumbnail.MARGIN_V, 20)
        if args.long:
            width, height = thumbnail.LONG_WIDTH, thumbnail.LONG_HEIGHT
            fontsize, margin_v, max_chars = (thumbnail.LONG_FONTSIZE,
                                             thumbnail.LONG_MARGIN_V,
                                             thumbnail.LONG_MAX_CHARS)
        if args.size:
            try:
                width, height = parse_size(args.size)
            except ValueError as e:
                print("مقاس غير صالح --size: %s" % e)
                return 2
            if (width, height) == (thumbnail.LONG_WIDTH,
                                   thumbnail.LONG_HEIGHT):
                fontsize, margin_v, max_chars = (thumbnail.LONG_FONTSIZE,
                                                 thumbnail.LONG_MARGIN_V,
                                                 thumbnail.LONG_MAX_CHARS)
        try:
            cmd_thumbnail(cfg, expand(video_path), hook, out_path,
                          args.time, width=width, height=height,
                          fontsize=fontsize, margin_v=margin_v,
                          max_chars=max_chars)
        except thumbnail.ThumbnailError as e:
            print("فشل توليد الصورة المصغرة: %s" % e)
            return 1
        return 0
    if args.cmd == "whisper-ass":
        # خيار تجريبي: يعمل فقط من بيئة faster-whisper
        # (.venv-whisper) — انظر WHISPER-TEST.md. لا يمس خط
        # silencedetect الافتراضي، ولا يُستخدم حين يختلف النص
        # المعروض عن النص المنطوق.
        try:
            phrases, text = whisper_captions.whisper_ass(
                expand(args.audio), expand(args.out), model=args.model,
                max_words=args.max_words, max_gap=args.max_gap,
                font_size=args.font_size)
        except whisper_captions.WhisperError as e:
            print("فشل توليد الكابشنات: %s" % e)
            return 1
        print("كُتب %d عبارة في %s" % (len(phrases), expand(args.out)))
        print("النص المسموع: %s" % text)
        print("راجع النص قبل النشر — حتى موديل small يخطئ في ~22% "
              "من كلمات سرد Piper (WHISPER-TEST.md).")
        return 0
    if args.cmd == "run":
        with _json_capture(_out):
            if args.demo:
                try:
                    # التجربة تعمل بخلفية headless دائمًا (المسار المجاني)
                    # — لا يُمرَّر افتراضي --backend (concat) هنا.
                    cmd_demo(cfg, args.out, dry_run=args.dry_run)
                except demo.DemoError as e:
                    return _emit_err(_out, "فشلت التجربة: %s" % e,
                                     hint="راجع إعداد التجربة والمسارات",
                                     code=1)
                except headless_stage.HeadlessError as e:
                    return _emit_err(_out, "فشل ريندر التجربة: %s" % e,
                                     hint="تأكد من توفر headless-editor",
                                     code=1)
                except long_narration.LongNarrationError as e:
                    return _emit_err(_out, "فشل سرد التجربة: %s" % e,
                                     hint="راجع نص السرد والصوت",
                                     code=1)
                except watermark.WatermarkError as e:
                    return _emit_err(
                        _out, "فشل إنهاء التجربة (شعار): %s" % e,
                        hint="راجع إعداد الشعار والخط",
                        code=1)
                return _emit_ok(_out, {"demo": True,
                                       "dry_run": args.dry_run,
                                       "out": expand(args.out)
                                       if args.out else None})
            return cmd_run(cfg, args.story, args.project,
                           expand(args.out) if args.out else None,
                           args.allow_fallback, args.dry_run, args.backend,
                           not args.no_watermark,
                           expand(args.cards_dir) if args.cards_dir else None,
                           args.grade, lang=eff_lang, resume=args.resume,
                           voice=args.voice, out=_out)
    if args.cmd == "quick":
        return cmd_quick(cfg, args.title, lang=eff_lang,
                         voice=args.voice,
                         out_path=expand(args.out) if args.out else None,
                         dry_run=args.dry_run,
                         allow_fallback=args.allow_fallback,
                         publish=args.publish,
                         allow_long=args.allow_long)
    if args.cmd == "generate-clip":
        return cmd_generate_clip(args.prompt, aspect=args.aspect,
                                 duration_seconds=args.duration_seconds,
                                 out=_out)
    if args.cmd == "check-job":
        return cmd_check_job(args.job_id,
                             wait_seconds=args.wait_seconds, out=_out)
    if args.cmd == "show-latest":
        return cmd_show_latest(kind=args.kind, out=_out, cfg=cfg)
    if args.cmd == "build-storyboard":
        return cmd_build_storyboard(args.brief,
                                    target_seconds=args.target_seconds,
                                    out=_out)
    if args.cmd == "rank-ideas":
        return cmd_rank_ideas(ideas_file=args.ideas_file, out=_out)
    if args.cmd == "review-draft":
        return cmd_review_draft(args.draft_id, args.decision,
                                note=args.note, out=_out)
    if args.cmd == "expand-motion-prompts":
        return cmd_expand_motion_prompts(cfg, args.prompts, args.out)
    if args.cmd == "seo-check":
        return cmd_seo_check(cfg, args.title, args.description,
                             args.tags, story_file=args.story_file,
                             as_json=args.json)
    if args.cmd == "title-lint":
        return cmd_title_lint(cfg, title=args.title, thumb=args.thumb,
                              titles_file=args.titles_file,
                              as_json=args.json)
    if args.cmd == "hook-score":
        return cmd_hook_score(cfg, hook=args.hook,
                              hook_file=args.hook_file,
                              story_file=args.story_file,
                              as_json=args.json)
    if args.cmd == "viral-rank":
        return cmd_viral_rank(cfg, args.videos_file, top=args.top,
                              as_json=args.json)
    if args.cmd == "retention-read":
        return cmd_retention_read(cfg, args.csv, duration=args.duration,
                                  transcript_file=args.transcript,
                                  as_json=args.json)
    if args.cmd == "channel-audit":
        return cmd_channel_audit(cfg, args.titles_file,
                                 hooks_file=args.hooks_file,
                                 thumb_texts_file=args.thumb_texts_file,
                                 dates_file=args.dates_file,
                                 retention_csv=args.retention_csv,
                                 duration=args.duration,
                                 title=args.title,
                                 description=args.description,
                                 tags=args.tags,
                                 as_json=args.json)
    if args.cmd == "trend-scout":
        return cmd_trend_scout(cfg, args.videos_file, top_n=args.top_n,
                               as_json=args.json)
    if args.cmd == "scene-shorts":
        return cmd_scene_shorts(cfg, args.video, args.scenes_file,
                                out_dir=args.out, phrases=args.phrases,
                                full_hook=args.full_hook or "",
                                as_json=args.json)
    if args.cmd == "tiktok-check":
        return cmd_tiktok_check(cfg, args.title, args.caption,
                                hook=args.hook, moral=args.moral or "",
                                story_file=args.story_file,
                                queue_file=args.queue_file,
                                needed=args.needed,
                                trend_keywords=args.trend_keywords,
                                as_json=args.json)
    if args.cmd == "script-check":
        return cmd_script_check(cfg, args.script, as_json=args.json,
                                timed_phrases=args.timed_phrases,
                                narration_audio=args.narration_audio,
                                narration_wpm=args.narration_wpm,
                                narration_duration=args.narration_duration)
    if args.cmd == "topic-brief":
        return cmd_topic_brief(cfg, theme=args.theme, input_file=args.input,
                               candidates_file=args.candidates_file,
                               queue_file=args.queue_file,
                               as_json=args.json)
    if args.cmd == "hook-title":
        return cmd_hook_title(cfg, args.video, args.title, out=args.out,
                              as_json=args.json, force=args.force)
    if args.cmd == "subscribe-cta":
        return cmd_subscribe_cta(cfg, args.video, text=args.text,
                                 out=args.out, as_json=args.json,
                                 force=args.force)
    if args.cmd == "reliability-report":
        return cmd_reliability_report(cfg, args.runs_json,
                                      window_days=args.window_days,
                                      as_json=args.json)
    if args.cmd == "failure-classify":
        return cmd_failure_classify(cfg, text=args.text, file=args.file,
                                    as_json=args.json)
    if args.cmd == "incident-probe":
        return cmd_incident_probe(cfg, args.context_json, mask=args.mask,
                                  mapping_out=args.mapping_out,
                                  as_json=args.json)
    if args.cmd == "id-mask":
        return cmd_id_mask(cfg, text=args.text, file=args.file,
                           mapping_out=args.mapping_out,
                           redact=args.redact, unmask=args.unmask,
                           mapping_file=args.mapping, as_json=args.json)
    if args.cmd == "runbook-check":
        return cmd_runbook_check(cfg, runbook=args.runbook,
                                 runbook_file=args.runbook_file,
                                 root=args.root, as_json=args.json)
    if args.cmd == "failure-drill":
        return cmd_failure_drill(cfg, drill=args.drill,
                                 all_drills=args.all,
                                 workdir=args.workdir, keep=args.keep,
                                 as_json=args.json)
    if args.cmd == "keyword-analyze":
        return cmd_keyword_analyze(cfg, keyword=args.keyword,
                                   metrics_json=args.metrics_json,
                                   keywords_json=args.keywords_json,
                                   as_json=args.json)
    if args.cmd == "content-optimize":
        return cmd_content_optimize(cfg, title=args.title,
                                    keyword=args.keyword,
                                    body_file=args.body_file,
                                    description=args.description,
                                    phrases_json=args.phrases_json,
                                    as_json=args.json)
    if args.cmd == "keyword-generate":
        return cmd_keyword_generate(cfg, seed=args.seed,
                                    corpus_json=args.corpus_json,
                                    limit=args.limit, as_json=args.json)
    if args.cmd == "micro-niche":
        return cmd_micro_niche(cfg, niches_json=args.niches_json,
                               library_json=args.library_json,
                               as_json=args.json)
    if args.cmd == "page-analyze":
        return cmd_page_analyze(cfg, page_json=args.page_json,
                                as_json=args.json)
    if args.cmd == "fresh-keywords":
        return cmd_fresh_keywords(cfg, trends_json=args.trends_json,
                                  days=args.days, today=args.today,
                                  as_json=args.json)
    if args.cmd == "topical-authority":
        return cmd_topical_authority(cfg, library_json=args.library_json,
                                     topics_json=args.topics_json,
                                     as_json=args.json)
    if args.cmd == "version":
        return cmd_version(as_json=bool(getattr(args, "json", False)))
    if args.cmd == "license":
        print("\n".join(license_lib.status_lines()))
        return 0
    if args.cmd == "request":
        if bool(args.text) == bool(args.text_file):
            print("اكتب الطلب نصًا أو مرّر --text-file (أحدهما فقط)")
            return 2
        text = args.text
        if args.text_file:
            try:
                with open(expand(args.text_file), encoding="utf-8") as f:
                    text = f.read()
            except OSError as e:
                print("تعذّر قراءة ملف الطلب: %s" % e)
                return 2
        try:
            result = request_flow.request_to_run(
                cfg, text, _request_chat_fn(cfg),
                expand(args.out) if args.out else None,
                run_fn=_request_run_fn(cfg), project=args.project,
                dry_run=args.dry_run, allow_fallback=args.allow_fallback)
        except request_flow.UsageCapError as e:
            # قرار موثّق (عقد ع1): لا رمز خروج 429/409 في ع1؛
            # فالرفع يرجع 1 (فشل) مع طباعة الحالة (429/409)
            # والرمز spend_cap ومهلة إعادة الضبط ليقرأها
            # السكربت — و4 مرفوض لأنه يعني في ع1 «يحتاج تسجيل
            # دخول/مهلة» لا «بُلغ حد إنفاق».
            print(str(e))
            print("الحالة: %s — الرمز: %s%s"
                  % (e.status, e.code,
                     (" — إعادة الضبط بعد %s ثانية" % e.retry_after)
                     if e.retry_after is not None else ""))
            return 1
        except request_flow.RequestFlowError as e:
            print(str(e))
            code = getattr(e, "exit_code", 1)
            if code not in (0, 1, 2, 3, 4, 5, 6, 7, 8, 130):
                code = 1
            return code
        except ValueError as e:
            print(str(e))
            return 2
        if result["status"] == "done":
            print("اكتمل الفيديو: %s" % result.get("output"))
        elif result["status"] == "queued":
            print("حُفظت القصة في الطابور (رقم %s) بلا مشروع جاهز — "
                  "جهّز مشروع OpenMontage ثم شغّل run"
                  % result.get("queue_number"))
        return 0
    if args.cmd == "publish":
        with _json_capture(_out):
            if args.preflight:
                rc = cmd_publish_preflight(cfg, args.video, args.title,
                                           args.caption, tags=args.tags,
                                           ai_voice=args.ai_voice)
                if rc == 0:
                    return _emit_ok(_out, {"preflight": True,
                                           "passed": True,
                                           "video": expand(args.video)})
                return _emit_err(
                    _out, "فشل فحص ما قبل النشر",
                    hint="أصلح الفيديو والكابشن ثم أعد الفحص",
                    code=1, human=False)
            platforms = [pl.strip() for pl in args.platforms.split(",")
                         if pl.strip()]
            bad = [pl for pl in platforms
                   if pl not in ("facebook", "youtube", "tiktok",
                                 "instagram")]
            if bad:
                return _emit_err(
                    _out, i18n_lib.t("publish_unknown_platforms", lang,
                                     ", ".join(bad)),
                    hint="المنصات المتاحة: facebook أو youtube أو "
                         "tiktok أو instagram",
                    code=2)
            if not platforms:
                return _emit_err(
                    _out, i18n_lib.t("publish_need_platform", lang),
                    hint="مرّر --platforms (مثال: facebook,youtube)",
                    code=2)
            tags = ([t.strip() for t in args.tags.split(",") if t.strip()]
                    if args.tags else None)
            schedule = None
            if args.schedule:
                try:
                    schedule = publish.parse_schedule(args.schedule)
                except publish.PublishError as e:
                    return _emit_err(
                        _out, i18n_lib.t("publish_schedule_error", lang, e),
                        hint="صيغة الموعد: ISO (مثال: 2026-12-01T21:00) "
                             "أو +دقائق",
                        code=2)
            return cmd_publish(cfg, args.video, args.title, args.caption,
                               thumbnail=args.thumbnail, platforms=platforms,
                               page_id=args.page_id, schedule=schedule,
                               privacy=args.privacy, tags=tags,
                               dry_run=args.dry_run,
                               skip_check=args.skip_check,
                               skip_caption_check=args.skip_caption_check,
                               allow_missing_manifest=(
                                   args.allow_missing_manifest),
                               generate_meta=args.generate_meta,
                               part=args.part, parts=args.parts, lang=lang,
                               ai_voice=args.ai_voice,
                               caption_qc=not args.no_caption_qc,
                               out=_out)
    if args.cmd == "youtube-auth":
        return cmd_youtube_auth(cfg, args.client_secrets, args.token)
    if args.cmd == "youtube-reauth":
        return cmd_youtube_reauth(cfg, args.client_secrets, args.token)
    if args.cmd == "long-video":
        try:
            return cmd_long_video(cfg, args, lang=lang)
        except long_video.LongVideoError as e:
            print("فشل الفيديو الطويل: %s" % e)
            return 1
        except long_narration.LongNarrationError as e:
            print("فشل سرد الفيديو الطويل: %s" % e)
            return 1
    if args.cmd == "help-ar":
        if getattr(args, "command", None) \
                and getattr(args, "group", None):
            print("اختر واحدًا: اسم أمر أو --group مجموعة — "
                  "لا الاثنين معًا")
            return 2
        if help_ar.print_help(getattr(args, "command", None),
                              full=getattr(args, "all", False),
                              group=getattr(args, "group", None)):
            return 0
        import difflib
        known = sorted({c.split()[0] for c, _d, _e
                        in help_ar.COMMANDS})
        near = difflib.get_close_matches(args.command or "", known,
                                         n=3)
        print("أمر غير معروف: %s%s — جرّب help-ar بلا اسم "
              "للقائمة الكاملة" % (
                  args.command,
                  (" — هل تقصد: %s؟" % "، ".join(near)) if near
                  else ""))
        return 2
    if args.cmd == "queue":
        if args.queue_cmd == "list":
            return cmd_queue_list(cfg, queue_file=args.queue_file,
                                  limit=args.limit)
        if args.queue_cmd == "add":
            return cmd_queue_add(cfg, args.title, args.text_file,
                                 parts=args.parts, note=args.note,
                                 queue_file=args.queue_file)
        if args.queue_cmd == "import":
            return cmd_queue_import(cfg, args.file, args.title,
                                    queue_file=args.queue_file,
                                    start=args.start)
        if args.queue_cmd == "validate":
            return cmd_queue_validate(cfg, queue_file=args.queue_file)
        if args.queue_cmd == "publish-status":
            return cmd_queue_publish_status(
                cfg, args.number, args.platform, args.status,
                queue_file=args.queue_file)
        if args.queue_cmd == "publish-summary":
            return cmd_queue_publish_summary(
                cfg, queue_file=args.queue_file)
        if args.queue_cmd == "pending":
            return cmd_queue_pending(cfg, args.platform,
                                     queue_file=args.queue_file)
        return 2
    if args.cmd == "analyze":
        if args.snapshot:
            return cmd_analyze_snapshot(cfg)
        return cmd_analyze(cfg, page_id=args.page_id,
                           channel_id=args.channel_id, dna=args.dna,
                           video=args.video, hook=args.hook,
                           subs_dir=args.subs_dir,
                           story_text=args.story_text,
                           slug=args.slug,
                           reference=args.reference,
                           story=args.story,
                           audio_profile=args.audio_profile)
    if args.cmd == "long-narration":
        try:
            cmd_long_narration(cfg, args.text, args.text_file,
                               args.out, args.gap, args.atempo,
                               voice=args.voice or _default_voice(cfg),
                               lang=eff_lang)
        except long_narration.LongNarrationError as e:
            print("فشل السرد الطويل: %s" % e)
            return 1
        except OSError as e:
            print("فشل قراءة ملف النص: %s" % e)
            return 1
        except ValueError as e:
            print(str(e))
            return 2
        return 0
    if args.cmd == "audiobook":
        try:
            result = cmd_audiobook(cfg, args.book, args.out,
                                   voice=args.voice or _default_voice(cfg),
                                   resume=args.resume)
        except audiobook.AudiobookError as e:
            print("فشل الكتاب الصوتي: %s" % e)
            return 1
        except OSError as e:
            print("فشل قراءة ملف الكتاب: %s" % e)
            return 1
        except ValueError as e:
            print(str(e))
            return 2
        return 0 if result["ok"] else 1
    if args.cmd == "quote-cards":
        try:
            paths = watermark.generate_quote_cards(
                args.ibra, args.hikma, args.mawiza, args.mawiza_source,
                expand(args.out_dir))
        except watermark.WatermarkError as e:
            print("فشل توليد البطاقات: %s" % e)
            return 1
        for pth in paths:
            print("بطاقة: %s" % pth)
        return 0
    if args.cmd == "run-queue":
        with _json_capture(_out):
            return cmd_run_queue(cfg, limit=args.limit,
                                 continue_on_error=args.continue_on_error,
                                 dry_run=args.dry_run,
                                 allow_fallback=args.allow_fallback,
                                 out=_out)
    if args.cmd == "analyze-ref":
        return cmd_analyze_ref(cfg, args.url, model=args.model)
    if args.cmd == "client-run":
        import client_orders
        return client_orders.cmd_client_run(cfg, args.order)
    if args.cmd == "process-queue":
        import client_orders
        return client_orders.cmd_process_queue(cfg)
    if args.cmd == "orders":
        import client_orders
        if args.orders_cmd == "confirm":
            return client_orders.cmd_confirm_payment(cfg, args.order_id,
                                                     confirmed_by=args.by)
        if args.orders_cmd == "list":
            return client_orders.cmd_list_orders(status=args.status)
        if args.orders_cmd == "trial":
            return client_orders.cmd_trial_status(args.whatsapp)
    if args.cmd == "ideas":
        return cmd_ideas(cfg, count=args.count, theme=args.theme,
                         add=args.add, queue_file=args.queue_file)
    if args.cmd == "daily":
        with _json_capture(_out):
            return cmd_daily(cfg, slot=args.slot,
                             execute=args.execute and not args.dry_run,
                             video=args.video, moral=args.moral,
                             question=args.question,
                             queue_file=args.queue_file,
                             auto_approve=args.auto_approve,
                             backend=args.backend, grade=args.grade,
                             use_ai=args.use_ai,
                             ai_min_score=args.ai_min_score,
                             out=_out)
    if args.cmd == "schedule":
        if not args.watch:
            ap.error("الأمر schedule يحتاج --watch")
        return cmd_schedule_watch(cfg, post_id=args.post_id,
                                  story_slug=args.story,
                                  slot=args.slot,
                                  moral=args.moral,
                                  question=args.question,
                                  next_part_time=args.next_part_time,
                                  execute=args.execute)
    if args.cmd == "batch":
        with _json_capture(_out):
            return cmd_batch(cfg, count=args.count, source=args.source,
                             execute=args.execute,
                             continue_on_error=args.continue_on_error,
                             queue_file=args.queue_file,
                             from_json=args.from_json,
                             no_spend=args.no_spend,
                             no_cache=args.no_cache,
                             out=_out)
    if args.cmd == "scene-plan":
        return cmd_scene_plan(cfg, story=args.story,
                              clips=args.clips,
                              queue_file=args.queue_file,
                              template=args.template,
                              template_hero=args.hero,
                              template_situation=args.situation,
                              template_moral=args.moral,
                              lang=lang,
                              template_lang=args.template_lang)
    if args.cmd == "tiktok-auth":
        return cmd_social_auth(cfg, "tiktok", token=args.token)
    if args.cmd == "instagram-auth":
        return cmd_social_auth(cfg, "instagram", token=args.token)
    if args.cmd == "tiktok-bundle":
        return cmd_tiktok_bundle(
            cfg, args.video, args.title, caption=args.caption,
            moral=args.moral, next_part=args.next_part,
            next_part_time=args.next_part_time, ai_voice=args.ai_voice,
            out_dir=args.out_dir, dry_run=args.dry_run)
    if args.cmd == "tiktok-status":
        return cmd_tiktok_status(cfg)
    if args.cmd == "tiktok-long":
        return cmd_tiktok_long(
            cfg, args.video_a, args.video_b, args.title,
            caption=args.caption, moral=args.moral,
            out_dir=args.out_dir, max_seconds=args.max_seconds,
            dry_run=args.dry_run, part_tags=args.part_tags)
    if args.cmd == "ab":
        if args.eval_set:
            return cmd_ab_eval_set(cfg, variants=args.variants,
                                   cost_per_video=args.cost_per_video)
        if not args.video:
            print("اختبار A/B يحتاج --video <ملف mp4> أو --eval-set")
            return 2
        return cmd_ab(cfg, args.video, args.hook_a, args.hook_b,
                      args.title, args.out_dir,
                      cost_per_video=args.cost_per_video,
                      variants=args.variants,
                      engine=args.engine,
                      balance_units=(cfg.get("veo") or {}).get(
                          "balance_units"),
                      ledger_entries=cost_ledger_lib.history(STUDIO_DIR))
    if args.cmd == "ab-results":
        return cmd_ab_results(cfg, args.ab_file)
    if args.cmd == "update":
        return cmd_update(cfg, dry_run=args.dry_run, repo=args.repo,
                          branch=args.branch)
    if args.cmd == "restore":
        if args.backup and args.file:
            print("حدد إما --backup أو --file، لا كليهما")
            return 1
        if args.backup:
            return cmd_restore_backup(cfg, args.backup,
                                      dry_run=args.dry_run, yes=args.yes)
        if args.file:
            return cmd_restore(cfg, args.file)
        print("حدد ملف النسخة: --backup <ملف.zip> أو --file <ملف.zip>")
        return 1
    if args.cmd == "backup":
        return cmd_backup(cfg, args.out_dir, keep=args.keep)
    if args.cmd == "preview":
        return cmd_preview(cfg, args.video, caption=args.caption,
                           first_comment=args.first_comment,
                           out_dir=args.out_dir, title=args.title)
    if args.cmd == "logs":
        return cmd_logs(cfg, today=not args.all_logs,
                        limit=args.limit)
    if args.cmd == "balance":
        return cmd_balance(cfg, balance=args.balance, renew=args.renew,
                           cost_min=args.cost_min,
                           cost_max=args.cost_max,
                           record=args.record, video=args.video,
                           clips=args.clips,
                           history_flag=args.history,
                           cap=args.cap,
                           set_balance=args.set_balance)
    if args.cmd == "jobs":
        if args.jobs_cmd in (None, "list"):
            # بلا فعل فرعي = list بافتراضياته (وسائط list
            # غير موجودة أصلًا عندها — getattr بالافتراضي).
            return cmd_jobs_list(
                cfg, status=getattr(args, "status", None),
                story=getattr(args, "story", None),
                date=getattr(args, "date", None),
                kind=getattr(args, "kind", None),
                limit=getattr(args, "limit", 20))
        if args.jobs_cmd == "show":
            return cmd_jobs_show(cfg, args.job_id)
        return 2
    if args.cmd == "reframe":
        return cmd_reframe(cfg, args.video, args.out,
                           focus_x=args.focus_x,
                           safety_margin=args.safety_margin)
    if args.cmd == "shorts-cut":
        return cmd_shorts_cut(cfg, args.video, out_dir=args.out,
                              count=args.count, phrases=args.phrases,
                              min_len=args.min_len, max_len=args.max_len)
    # أمر مسجَّل في المحلل بلا dispatch: خطأ صريح لا نجاح صامت.
    return _emit_err(
        _out,
        "الأمر «%s» مسجَّل بلا معالج تنفيذ — عيب توصيل، "
        "أبلغ عنه ولا تعتبره منجزًا." % args.cmd,
        hint="شغّل: python3 studio.py help-ar",
        code=2)


if __name__ == "__main__":
    sys.exit(main())
