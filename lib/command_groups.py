#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مجموعات أوامر اسمية — `lib/command_groups.py` (المرحلة 6، جولة CLI-Anything).

دوال نقية فوق قاموس مخطط من ``lib.command_schema.export_schema`` —
بلا استيراد ``studio.py``: المجموعات الثماني تغطي الأوامر
الـ212 كلها (كل أمر في مجموعة واحدة بالضبط)، وأسماؤها أوامر
عليا موجودة فعلًا في
المخطط، وتُكتشف عبره — أي أن ``list_groups`` و``commands_in_group``
ترجعان فقط الأوامر الحاضرة في المخطط المعطى، فمخطط أقدم (أو
وهمي) بلا أمر ما لا يظهره في مجموعته. الأسماء القديمة تبقى
أوامر عليا كما هي؛ المجموعات إضافية فقط ولا تستبدل شيئًا.

المجموعة المجهولة ترجع ``[]`` (و``group_of`` ترجع ``None``)
بلا استثناء أبدًا؛ والمخطط غير القاموس يرفع ``TypeError``
(مثل ``lib.skillgen``).

من الصفر بالكامل — بلا كود منسوخ من أي مستودع.
"""

# مجموعات اسمية: كل قيمة قائمة أسماء أوامر عليا (بالترتيب المقصود
# للعرض)، وكل اسم فيها أمر حقيقي في `studio.py` — لا أمر مخترع.
# المجموعات منفصلة: لا أمر في مجموعتين.
GROUPS = {
    # خط إنتاج الفيديو (51 أمرًا)
    'video': ['run', 'produce', 'assemble', 'publish', 'script', 'check', 'queue', 'run-queue', 'batch', 'daily', 'quick', 'generate-clip', 'build-storyboard', 'scene-shorts', 'shorts-cut', 'reframe', 'preview', 'transcode', 'compress-output', 'fx', 'trim', 'grade', 'thumbnail', 'quote-cards', 'quote-video', 'long-video', 'scene-plan', 'scene-style', 'schedule', 'puppet', 'avatar-job', 'manifest', 'check-job', 'show-latest', 'expand-motion-prompts', 'clip-rank', 'caption-templates', 'video-breakdown', 'transcript-edit', 'html-frame', 'caption-edit', 'caption-qc', 'karaoke-ass', 'srt-ass', 'whisper-ass', 'subscribe-cta', 'persona-video-kit', 'visual-plan', 'remake-kit', 'take-kit', 'pipeline-kit'],
    # الصوت والسرد (12 أمرًا)
    'audio': ['voice-roster', 'voice-clone', 'narration-gate', 'redub', 'fix-audio', 'clean-audio', 'long-narration', 'audiobook', 'tts-serve', 'tts-mcp', 'phoneme-coverage', 'arabic-text'],
    # النشر والمنصات (12 أمرًا)
    'publish': ['youtube-auth', 'youtube-reauth', 'tiktok-auth', 'instagram-auth', 'tiktok-bundle', 'tiktok-long', 'tiktok-status', 'request', 'publish-guard', 'publish-meta', 'comment-triage', 'notify-outbox'],
    # النمو/SEO والأداء (37 أمرًا)
    'growth': ['seo-check', 'title-lint', 'hook-score', 'viral-rank', 'retention-read', 'channel-audit', 'trend-scout', 'keyword-analyze', 'keyword-generate', 'content-optimize', 'micro-niche', 'page-analyze', 'fresh-keywords', 'topical-authority', 'topic-brief', 'hook-title', 'analyze', 'analyze-ref', 'tiktok-check', 'ab', 'ab-results', 'ideas', 'rank-ideas', 'review-draft', 'script-check', 'trend-radar', 'trend-watch', 'yt-research', 'perf-memory', 'metrics-board', 'growth-kit', 'recycle', 'prompt-bank', 'dilemma-votes', 'research-kit', 'reach-kit', 'saas-kit'],
    # الذكاء والنماذج المحلية (16 أمرًا)
    'ai': ['llm-status', 'local-ai', 'music-gen', 'model-router', 'studio-ai', 'token-pool', 'relay-kit', 'switch-model', 'keys', 'router', 'agent-ui', 'mcp-kit', 'flow-graph', 'teach', 'opencode-kit', 'llmfit-kit'],
    # الموثوقية/SRE والحوكمة (46 أمرًا)
    'reliability': ['today', 'doctor', 'status', 'reliability-report', 'failure-classify', 'incident-probe', 'runbook-check', 'failure-drill', 'sentinel', 'balance', 'usage', 'models', 'logs', 'jobs', 'routines', 'check-back', 'update', 'restore', 'backup', 'export', 'protect', 'debug-config', 'id-mask', 'dep-audit', 'apk-audit', 'workflow-check', 'stage-gate', 'governance', 'boundary', 'routine-guard', 'run-policy', 'code-graph', 'ops', 'tools-compact', 'context-store', 'read-log', 'search-log', 'stock-dashboard', 'release-guard', 'parity-ledger', 'checkin-plan', 'credit-ledger', 'web-design-kit', 'defense-kit', 'foss-kit', 'rscode-kit'],
    # الفريق/التنسيق (24 أمرًا)
    'team': ['team', 'approval', 'orders', 'client-run', 'process-queue', 'handoffs', 'brief', 'workers', 'send-work', 'wait-job', 'interrupt-job', 'wait', 'events', 'inspect', 'control', 'recipe', 'triage', 'round-pack', 'fleet', 'case-router', 'webhook', 'round-state', 'board', 'goal-loop'],
    # الميتا والاكتشاف والإعداد (14 أمرًا)
    'meta': ['version', 'license', 'help-ar', 'init', 'setup', 'schema', 'registry', 'templates', 'skillgen', 'groups', 'contract', 'capabilities', 'features', 'settings'],
}


# أوامر تجريبية (عيب تجربة 2026-12-14): أوامر ضعيفة/استكشافية
# كانت تظهر في groups/help كأنها ناضجة مثل أوامر خط الإنتاج.
# العلامة هنا مصدر واحد: أي عرض (groups list/show، help-ar)
# يقرأها من هنا ويُلحق «(تجريبي)» بالاسم — لا قائمة ثانية
# تتقادم في ملف العرض. الأسماء أوامر عليا حقيقية في GROUPS.
# الإخفاء الافتراضي (2026-12-14): عروض المساعدة الافتراضية
# (--help وhelp-ar بلا --all) تمرّر include_experimental=False
# فتختفي الستة من الملخص، وتبقى تعمل وتظهر معلَّمة عند طلب
# الكامل. الافتراضي في دوال هذا الملف يبقى الشمول الكامل
# (تغطية المجموعات وعقد JSON في groups لا ينقصان).
EXPERIMENTAL = frozenset({
    "run-policy", "flow-graph", "agent-ui", "mcp-kit",
    "boundary", "routine-guard",
})

EXPERIMENTAL_LABEL_AR = "تجريبي"


def is_experimental(command):
    """هل أمر (اسم علوي أو مسار كامل) معلَّم تجريبيًا؟"""
    if not isinstance(command, str):
        return False
    words = command.strip().split()
    return bool(words) and words[0] in EXPERIMENTAL


def experimental_commands(schema):
    """الأوامر التجريبية الحاضرة في المخطط، مرتبة أبجديًا.

    الاكتشاف عبر المخطط مثل المجموعات: أمر تجريبي غائب عن
    مخطط أقدم لا يظهر. مخطط غير قاموس يرفع TypeError.
    """
    present = _top_level_names(schema)
    return sorted(EXPERIMENTAL & present)


def display_name(command):
    """اسم أمر للعرض: «run-policy (تجريبي)» أو الاسم كما هو.

    نقطة التوصيل الوحيدة للعروض: groups/help يمرّران كل اسم
    هنا بدل طباعته خامًا، فتظهر العلامة أينما عُرض الأمر.
    """
    if is_experimental(command):
        return "%s (%s)" % (command.strip(), EXPERIMENTAL_LABEL_AR)
    return command


def _top_level_names(schema):
    """مجموعة أسماء الأوامر العليا في المخطط."""
    if not isinstance(schema, dict):
        raise TypeError("schema must be a dict from export_schema")
    return {entry.get("name") for entry in schema.get("commands") or []
            if isinstance(entry, dict)}


def _visible(members, include_experimental):
    """أعضاء مجموعة للعرض: بلا التجريبية إن لم تُطلب صراحة."""
    if include_experimental:
        return list(members)
    return [cmd for cmd in members if cmd not in EXPERIMENTAL]


def list_groups(schema, include_experimental=True):
    """ارجع ``{المجموعة: [الأوامر الحاضرة في المخطط]}``.

    كل مجموعة من ``GROUPS`` تظهر دائمًا (ولو بقائمة فارغة إن
    لم يحضر أي أمر من أوامرها في المخطط)؛ والترتيب داخل كل
    قائمة هو ترتيب ``GROUPS``. القوائم نسخ — تعديلها لا يغيّر
    ``GROUPS``. ``include_experimental=False`` يخفي الأوامر
    التجريبية الستة (عرض المساعدة الافتراضي) دون مساس
    بالتغطية الكاملة الافتراضية هنا.
    """
    present = _top_level_names(schema)
    return {group: [cmd for cmd in _visible(members,
                                             include_experimental)
                    if cmd in present]
            for group, members in GROUPS.items()}


def group_of(command, schema):
    """ارجع مجموعة أمر، أو ``None`` إن لم يوجد.

    ``command`` اسم أمر علوي (``"run"``) أو مسار كامل
    (``"queue add"`` — تُؤخذ كلمته الأولى)؛ وأمر ليس في
    المخطط المعطى يرجع ``None`` حتى لو كان في ``GROUPS``
    (المجموعات مكتشفة عبر المخطط). اسم غير نصي أو فارغ
    يرجع ``None`` بلا استثناء.
    """
    if not isinstance(command, str):
        return None
    words = command.strip().split()
    if not words:
        return None
    name = words[0]
    if name not in _top_level_names(schema):
        return None
    for group, members in GROUPS.items():
        if name in members:
            return group
    return None


def list_groups_detailed(schema, include_experimental=True):
    """``{المجموعة: [{name, experimental, display}]}``.

    نسخة العرض من list_groups: كل أمر مع علامته التجريبية
    واسمه المعروض — لتوصيل groups (JSON وبشري) وhelp-ar
    دون إعادة اشتقاق العلامة في ملف العرض.
    ``include_experimental=False`` يخفي التجريبية من العرض.
    """
    return {group: [{"name": cmd,
                     "experimental": is_experimental(cmd),
                     "display": display_name(cmd)}
                    for cmd in members]
            for group, members in list_groups(
                schema,
                include_experimental=include_experimental).items()}


def commands_in_group(group, schema, include_experimental=True):
    """ارجع أوامر مجموعة الحاضرة في المخطط، بالترتيب.

    المجموعة المجهولة (أو غير النصية) ترجع ``[]`` بلا
    استثناء؛ والقائمة نسخة — تعديلها لا يغيّر ``GROUPS``.
    ``include_experimental=False`` يخفي التجريبية من العرض.
    """
    if not isinstance(group, str) or group not in GROUPS:
        return []
    present = _top_level_names(schema)
    return [cmd for cmd in _visible(GROUPS[group],
                                     include_experimental)
            if cmd in present]
