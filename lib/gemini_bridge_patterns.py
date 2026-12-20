# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط ربط Gemini بـMuse — المشروع فقط، من الصفر.

منشور فيسبوك 2026-12-19 يروّج أداة gemini-api-cli
الرسمية من Google لتشغيل Gemini داخل Muse/
Claude Code/Codex/Cursor بسبع قدرات: صور، فيديو،
تعليق صوتي، موسيقى، PDF ضخمة، بحث عميق خلفي،
تحليل يوتيوب. قُرئ كاملًا بموصّل فيسبوك مع تعليقاته؛
التعليقات مليئة أكواد إحالة Muse لم تُستخدم.

الحقيقة عندنا: Gemini مربوط أصلًا بموصّل رسمي
custom.gemini بمفتاح في الخزنة (تحقق حي list-models
2026-12-20)، فلا تثبيت أداة خارجية ولا لصق مفتاح في
شات. المبني من الصفر: موجّه قدرات سبع بمسار مشروع
لكل واحدة (موصّل رسمي/واجهة رسمية بحسابه/محلي)،
بوابة مبلغ fail-closed للمدفوع (صور/فيديو/موسيقى
API بلا حصة مجانية مقاسة)، حفظ مخرجات في مجلد
المشروع بأسماء حتمية وبيان مصدر، وبحث خلفي بمهلة
واستئناف. لا شبكة هنا: خطة محلية، وفشلها لا يعطّل
النشر.

المرفوض بالاسم: لصق مفتاح API في شات أو ملف، أكواد
إحالة التعليقات وحصدها، كوكيز/جلسات، واجهات داخلية،
حسابات متعددة لحصد حصة، دفع بلا موافقة مبلغ، إرسال
أسرار/بيانات شخصية لـGemini.
"""
from lib import strict as _strict

CHECKED = "2026-12-20"

REJECTED = (
    "paste_api_key_in_chat_or_file",
    "invite_code_harvesting",
    "cookies_or_sessions",
    "internal_interfaces",
    "multi_account_quota_harvest",
    "paid_without_amount_approval",
    "send_secrets_to_gemini",
    "install_external_tool_with_key",
)

# القدرات السبع: مسار مشروع واحد + حالة الحصة المقاسة
# عندنا (لا ادعاء مجانية بلا قياس).
CAPABILITIES = {
    "image": {"route": "official_connector_or_app",
              "free_quota_measured": False,
              "paid_gate": True,
              "fallback": "local_stills_pipeline"},
    "video": {"route": "official_app_flow_vids",
              "free_quota_measured": True,
              "paid_gate": True,
              "fallback": "still_images"},
    "voiceover": {"route": "official_connector_tts",
                  "free_quota_measured": True,
                  "paid_gate": False,
                  "fallback": "piper_local"},
    "music": {"route": "local_generated",
              "free_quota_measured": True,
              "paid_gate": True,
              "fallback": "local_generated"},
    "pdf": {"route": "official_connector",
            "free_quota_measured": True,
            "paid_gate": False,
            "fallback": "local_extract"},
    "deep_research": {"route": "official_connector",
                      "free_quota_measured": True,
                      "paid_gate": False,
                      "fallback": "web_search_cited"},
    "youtube_analysis": {"route": "official_connector",
                         "free_quota_measured": True,
                         "paid_gate": False,
                         "fallback": "youtube_data_api"},
}


def route_capability(name, *, amount_approved=False):
    """موجّه قدرة: مجهولة أو مدفوعة بلا موافقة = احتياطي."""
    cap = CAPABILITIES.get(str(name or "").strip().lower())
    if cap is None:
        return {"capability": str(name or ""), "ok": False,
                "route": "rejected_unknown",
                "reason": "unknown_capability_fail_closed"}
    if cap["paid_gate"] and amount_approved is not True \
            and not cap["free_quota_measured"]:
        return {"capability": name, "ok": False,
                "route": cap["fallback"],
                "reason": "paid_no_free_quota_amount_approval"}
    return {"capability": name, "ok": True,
            "route": cap["route"], "fallback": cap["fallback"]}


def output_manifest(project, capability, count=1):
    """بيان مخرجات حتمي داخل مجلد المشروع بلا أسرار."""
    n = _strict.require_int(count, "count", min=1)
    safe = "".join(c if c.isalnum() or c in "-_" else "-"
                   for c in str(project or "project"))[:40]
    cap = _strict.require_choice(
        str(capability or "").lower(), tuple(CAPABILITIES),
        "capability")
    return {"project": safe, "capability": cap,
            "files": ["%s/%s-%02d" % (safe, cap, i + 1)
                      for i in range(n)],
            "provenance": "gemini_official_connector",
            "secrets_included": False}


def background_research_plan(topic, *, timeout_s=900):
    """بحث خلفي بمهلة واستشهاد، 429 إيقاف صلب."""
    t = _strict.require_number(timeout_s, "timeout_s",
                               min=30)
    return {"topic": str(topic or "")[:200],
            "timeout_s": t, "citation_required": True,
            "on_429": "hard_stop_no_provider_switch",
            "resume": "skip_completed_subqueries"}


def plan_gemini_bridge(cfg=None):
    routes = {name: route_capability(name)["route"]
              for name in CAPABILITIES}
    return {"paid": False, "network": False,
            "checked": CHECKED,
            "connector": "custom.gemini_official_vault_key",
            "capabilities": routes,
            "rejected": list(REJECTED),
            "detail_ar": "Gemini مربوط بموصّل رسمي بمفتاح "
                         "خزنة؛ 7 قدرات بموجّه وبوابة مبلغ، "
                         "بلا لصق مفتاح وبلا أكواد إحالة"}
