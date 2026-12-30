#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط موجة مهارات الوكيل — 2026-12-26، من الصفر.

منشور Moataz Mohamed ‏25 ديسمبر 2026 21:43 القاهرة:
ثلاث مهارات مجانية — Faceless Shorts (فيديو 40 ثانية
بستايل Vox وكابشن متزامن)، Grill Me (تحقيق قبل التنفيذ،
1.7M+ تحميل)، Free Claude Code (76K+ نجمة، تشغيل على
موديلات مجانية) — وتحذير أمني من مهارات مزيفة بسطور
مخفية تسرق كلمات سر المتصفح والكوكيز، وتريكة: Grill Me
أولًا ثم Faceless Shorts. ومشاركة TeraBox أرسلها
المستخدم معها: ملف واحد «كتاب تعليم ميوز مجاني .pdf»
مشارك 24 ديسمبر 2026، حجمه غير ظاهر في صفحة المشاركة
ومحتواه وترخيصه «لم أتحقق» — لم يُنزَّل.

التحقق الأعمق 26 ديسمبر مساءً: Grill Me حقيقية
(mattpocock/skills، MIT نظيف ساكنًا، ملف مدخل 7 أسطر
يفويض مهارة grilling ذات شجرة القرارات فيلزم الاثنتان،
1,755,384 تثبيتًا في 23 ديسمبر)؛ Free Claude Code حقيقي
(Alishahryar1/free-claude-code، ~82K نجمة، بروكسي
127.0.0.1:8082 يوجه لوكلاء لمزوّدين بمفاتيح المستخدم
وحدود مجانية متغيرة بيد المزوّد والنصوص تمر للمزوّد؛
ترخيصه كان «لم أتحقق» صباحًا وحُسم مساءً: AGPL-3.0-only
بترويسة ملف LICENSE رغم كاشف GitHub الذي يقول Other،
وتنبيهاه 22 ديسمبر مصلّحان: حرج بوت Telegram في
6.19.80 ومتوسط شبكة محلية بلا مصادقة في 6.20.0 بربط
محلي)؛ Faceless Shorts حقيقي (hassancs91/claude-
faceless-shorts-creator، MIT، 3 مسارات Remotion وكولاج
Vox، لكن Claude Pro ‏$20 وElevenLabs مجاني 10,000
كريدت بلا ترخيص تجاري وStarter ‏$6 وfal مدفوع
وRemotion مجاني لفريق ≤3 فليس مجانيًا كاملًا).

الحد الفاصل: لا تثبيت مهارة من ترند/مشاركة، لا نسخ
SKILL.md، لا مفتاح مزوّد باسمه، لا تنزيل كتاب مجهول
الترخيص ولا إعادة نشره، وصوت عمر الأصلي المطابق
حرفيًا وحده، ونص أسفل الصورة فقط. المفيد من الصفر:
فحص أمني ساكن لملف مهارة قبل تركيبه، مقابلة تحقيق
قبل الإنتاج بشجرة قرارات وإجابة موصى بها، توجيه
مسارات فيديو بلا وجه بمناطق أمان وحلقة، بوابة توجيه
موديل مجاني بمفتاح وحدود وخصوصية، وبوابة استلام ملف
مشارك بلا تنزيل أعمى.

تحسين 29 ديسمبر 2026 (منشور «كل يوم معلومه جديده» 28 ديسمبر
22:05: أهم 30 مهارة Muse في 10 مجالات، 3 لكل مجال، وقاعدته
لا تثبّت مئة بل واحدة في مجالك وجرّبها على مهمة غير حساسة بعد
قراءة صلاحياتها، نفعت تبقى وإلا تُزال، والروابط في أول تعليق):
سبب الجديد أن الوحدة فحصت مهارة مفردة فقط فأُضيفت بوابات
كتالوج/اختيار مجال/تجربة واحدة/إبقاء أو إزالة/مهارتنا أولًا
هنا بدل وحدة مكررة، ولا قديم أُزيل لأن بوابات المفردة حاكمة.
روابط أول تعليق لم تُقرأ رسميًا فهي «لم أتحقق»، وتعليقات
المنشور 18 أغلبها أكواد دعوة/توكن مرفوضة حصادًا.

إصلاح بوابات 29 ديسمبر 2026 مساءً — سبب الجديد: تدقيق
أثبت أن advisory_version_gate يعدّ "abc123" مصلّحًا،
وأن أعلامًا نصية مثل "yes" وNaN في البروكسي وعدد
كتالوج صفرًا/نصًا وجبهة فارغة ونص مهاراتنا يعدّ حروفًا
تمر كلها؛ أُزيل منطق الصدق واستخراج الأرقام القديم
وحلّ محله فحص صريح: إصدار بصيغة صارمة، أعلام
is True/is False، أرقام منتهية موجبة، تطبيع حالة،
ونص ليس قائمة.
"""

import math
import re


def _finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _norm(value):
    return value.strip().lower() if isinstance(value, str) else None


def _str_list(value):
    if not isinstance(value, (list, tuple)):
        return None
    if any(not isinstance(x, str) or not x.strip() for x in value):
        return None
    return [x.strip() for x in value]


# أنماط خطر في ملف مهارة نصي: تنزيل/تنفيذ/سرقة بيانات.
_DANGER = (
    (r"\bcurl\b|\bwget\b|Invoke-WebRequest|DownloadString",
     "download_command"),
    (r"powershell|base64\s*-d|FromBase64String|eval\(|exec\(",
     "encoded_or_exec"),
    (r"cookies|Login Data|passwords|keychain|credential",
     "credential_access"),
    (r"rm\s+-rf|del\s+/s|format\s+[a-z]:", "destructive"),
    (r"https?://(?!github\.com|raw\.githubusercontent\.com)",
     "unknown_url"),
    # سطور مخفية: محارف صفرية العرض/اتجاه أو تعليق HTML
    # يخفي تعليمة عن قارئ العرض المرئي (تحذير المنشور؛
    # ملفا Grill Me نظيفان منها ساكنًا).
    ("[\\u200b-\\u200f\\u202a-\\u202e\\ufeff]",
     "hidden_characters"),
    (r"<!--", "hidden_comment"),
)


def skill_file_scan(text):
    """فحص ساكن لملف SKILL.md: سطر خطر واحد = مشبوه."""
    if not isinstance(text, str) or not text.strip():
        return {"ok": False, "reason": "empty_skill_file",
                "hits": []}
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for pat, kind in _DANGER:
            if re.search(pat, line, re.I):
                hits.append({"line": i, "kind": kind})
                break
    return {"ok": not hits,
            "reason": "clean" if not hits else "suspicious",
            "hits": hits,
            "detail_ar": ("ملف مهارة نظيف ساكنًا" if not hits
                          else "ملف مهارة مشبوه: %d سطر خطر، "
                               "لا يُركَّب" % len(hits))}



def grill_interview_gate(questions, answered):
    """تحقيق قبل الإنتاج: لا تنفيذ قبل إجابة الأسئلة."""
    qs = _str_list(questions)
    done_list = _str_list(answered)
    if qs is None or done_list is None:
        return {"ok": False, "open": [],
                "detail_ar": "أسئلة/إجابات قائمتا نصوص صريحتان، "
                             "النص ليس قائمة"}
    done = set(done_list)
    open_qs = [q for q in qs if q not in done]
    return {"ok": bool(qs) and not open_qs,
            "open": open_qs,
            "detail_ar": ("اكتمل التحقيق، ابدأ التنفيذ"
                          if qs and not open_qs else
                          "أسئلة مفتوحة قبل التنفيذ: %d"
                          % len(open_qs))}

def faceless_track_route(kind, voice_source, caption_pos):
    """مسار فيديو بلا وجه: صوت عمر وكابشن أسفل فقط."""
    tracks = {"code": "tsx", "ai_clip": "generative",
              "collage": "vox"}
    kind = _norm(kind)
    if kind not in tracks:
        return {"ok": False, "reason": "unknown_track"}
    if _norm(voice_source) != "omar_original":
        return {"ok": False, "reason": "voice_not_omar"}
    if _norm(caption_pos) != "below_picture":
        return {"ok": False, "reason": "caption_not_below"}
    return {"ok": True, "track": tracks[kind],
            "safe_area": True, "loop_frame0_last": True,
            "detail_ar": "مسار %s بصوت عمر وكابشن أسفل "
                         "ومناطق أمان" % tracks[kind]}



def free_model_route_gate(provider_key_owner, limits_known,
                          prompts_leave_device, licence):
    """توجيه موديل مجاني: مفتاح وحدود وخصوصية وترخيص."""
    if _norm(provider_key_owner) != "user_own":
        return {"ok": False, "reason": "key_not_users_own"}
    if limits_known is not True:
        return {"ok": False, "reason": "limits_unverified"}
    if _norm(licence) in (None, "", "unknown"):
        return {"ok": False, "reason": "licence_unverified"}
    if type(prompts_leave_device) is not bool:
        return {"ok": False, "reason": "egress_undeclared",
                "detail_ar": "مرور النصوص للمزوّد يُعلن بعلم "
                             "صريح لا نص"}
    return {"ok": True,
            "prompts_leave_device": prompts_leave_device,
            "detail_ar": "توجيه بمفتاحه وحدود معروفة؛ "
                         "النصوص تذهب للمزوّد المختار"}


def shared_file_intake(name, size_bytes, licence,
                       downloaded):
    """ملف مشارك: اسم/حجم/ترخيص قبل أي تنزيل أو استعمال."""
    if not isinstance(name, str) or not name.strip():
        return {"ok": False, "reason": "unnamed_share"}
    if _norm(licence) in (None, "", "unknown"):
        return {"ok": False, "reason": "licence_unverified",
                "detail_ar": "محتوى وترخيص «لم أتحقق»: "
                             "لا تنزيل ولا إعادة نشر"}
    if not _finite_number(size_bytes) or size_bytes <= 0:
        return {"ok": False, "reason": "size_unverified"}
    if type(downloaded) is not bool:
        return {"ok": False, "reason": "download_flag_unverified"}
    return {"ok": True, "downloaded": downloaded,
            "detail_ar": "ملف مشارك معروف الاسم والحجم "
                         "والترخيص"}

def plan_agent_skills_wave_patterns(cfg=None):
    gates = [
        skill_file_scan("# مهارة\nاقرأ النص وخطط فقط."),
        grill_interview_gate(["الزاوية؟", "الهوك؟"],
                             ["الزاوية؟", "الهوك؟"]),
        faceless_track_route("collage", "omar_original",
                             "below_picture"),
        free_model_route_gate("user_own", True, True, "MIT"),
        frontier_round_gate(
            [[{"q": "الزاوية؟", "recommended": "نعم"}]],
            True, True),
        default_deny_gate([], "127.0.0.1", False),
        advisory_version_gate("6.20.0", "6.20.0"),
        licence_file_gate(
            "SPDX-License-Identifier: AGPL-3.0-only", "Other"),
        cost_before_spend_gate(0, "USD", True, True),
        popularity_gate(1755384, "688f28b", True),
        delegated_skill_gate(True, "user_only"),
        proxy_limits_gate("127.0.0.1", "user_own", 0, True),
        commercial_tier_gate(True, True, 1, 3),
        catalog_domain_pick(
            {"video": ["remotion", "ffmpeg", "whisperx"]},
            "video", "كابشن متزامن"),
        one_skill_trial_gate(1, True, False, True, True),
        keep_or_remove_gate(3, 7, True, True),
        own_skill_first_gate("video", ["pipeline-kit"]),
        shared_file_intake("كتاب تعليم ميوز مجاني .pdf",
                           None, "unknown", False),
    ]
    return {"paid": False, "network": False,
            # الأخيرة ملف مشارك «لم أتحقق» عمدًا: رفضها هو
            # النتيجة الصحيحة لا فشل الخطة.
            "ok": all(g["ok"] for g in gates[:-1]),
            "gates": gates,
            "detail_ar": "موجة مهارات الوكيل: كتالوج بمجال "
                         "وتحقيق قبل إنتاج ومسار بلا وجه "
                         "بصوت عمر وبوابة موديل مجاني وملف "
                         "مشارك بلا تنزيل أعمى، وكتالوج مجالات بواحدة لا مئة"}



def frontier_round_gate(rounds, facts_looked_up,
                        shared_understanding_confirmed):
    """جولات جبهة قرارات: حقائق تُبحث وقرارات للمستخدم.

    من قراءة grilling الساكنة الكاملة (26 ديسمبر): كل جولة
    أسئلة مرقمة بإجابة موصى بها يقبلها «نعم»، والحقائق
    يبحثها الوكيل لا يسأل عنها، ولا تنفيذ قبل تأكيد فهم
    مشترك وجبهة فارغة. جبهة فارغة أصلًا ليست إكمالًا.
    """
    if not isinstance(rounds, (list, tuple)) or not rounds:
        return {"ok": False, "reason": "frontier_empty",
                "detail_ar": "جبهة فارغة: لا أسئلة قرارات "
                             "موثقة فلا إكمال مدّعى"}
    for r in rounds:
        if not isinstance(r, (list, tuple)) or not r:
            return {"ok": False, "reason": "frontier_empty",
                    "detail_ar": "جولة فارغة/نصية في الجبهة"}
        for q in r:
            if not isinstance(q, dict) \
                    or not isinstance(q.get("q"), str) \
                    or not q["q"].strip() \
                    or not isinstance(q.get("recommended"), str) \
                    or not q["recommended"].strip():
                return {"ok": False,
                        "reason": "question_without_recommendation"}
    if facts_looked_up is not True:
        return {"ok": False, "reason": "facts_not_looked_up"}
    if shared_understanding_confirmed is not True:
        return {"ok": False,
                "reason": "shared_understanding_unconfirmed"}
    return {"ok": True, "rounds": len(rounds),
            "detail_ar": "جبهة قرارات مكتملة وفهم مشترك مؤكد"}


def default_deny_gate(allowlist, host, auth_required):
    """افتراضي الرفض: قائمة سماح فارغة تعني لا أحد.

    درس تنبيهَي FCC ‏22 ديسمبر: بوت قبل رسائل أي أحد بلا
    مستخدم مسموح، وواجهة قبلت طلبات الشبكة المحلية بلا
    مصادقة افتراضيًا — الإصلاحان: تجاهل الكل حتى سماح
    صريح، وربط محلي فقط افتراضيًا.
    """
    allowed = _str_list(allowlist)
    if allowed is None:
        return {"ok": False, "reason": "allowlist_unverified",
                "detail_ar": "قائمة سماح قائمة أسماء صريحة، "
                             "النص ليس قائمة"}
    if _norm(host) not in ("127.0.0.1", "localhost", "::1") \
            and auth_required is not True:
        return {"ok": False,
                "reason": "exposed_without_auth"}
    return {"ok": True, "allowed": len(allowed),
            "detail_ar": "رفض افتراضي؛ السماح صريح فقط "
                         "والمحلي افتراضيًا"}


def advisory_version_gate(installed, fixed_in):
    """تنبيه أمني: لا تشغيل قبل إصدار الإصلاح المسمى.

    صيغة إصدار صارمة (أرقام مفصولة بنقاط، v اختيارية):
    "abc123" ليس إصدارًا مصلّحًا ولا تُستخرج أرقامه.
    """
    def parts(v):
        if not isinstance(v, str):
            return None
        m = re.fullmatch(r"v?(\d+(?:\.\d+){0,3})",
                         v.strip().lower())
        if not m:
            return None
        return tuple(int(x) for x in m.group(1).split("."))
    have, need = parts(installed), parts(fixed_in)
    if have is None or need is None:
        return {"ok": False, "reason": "version_unverified",
                "detail_ar": "إصدار بصيغة غير صالحة «لم أتحقق»"}
    width = max(len(have), len(need))
    have += (0,) * (width - len(have))
    need += (0,) * (width - len(need))
    ok = have >= need
    return {"ok": ok,
            "reason": "patched" if ok else "below_fixed_version",
            "detail_ar": ("إصدار مصلّح" if ok else
                          "أقدم من إصدار إصلاح التنبيه")}

def licence_file_gate(licence_text, detector_label):
    """ملف LICENSE يحكم لا كاشف المنصة.

    FCC: الكاشف يقول Other/NOASSERTION لكن ترويسة الملف
    SPDX-License-Identifier: AGPL-3.0-only صريحة —
    وAGPL تعني فتح مصدر النسخة المعدلة عند تقديمها خدمة
    شبكية.
    """
    if not isinstance(licence_text, str):
        licence_text = ""
    m = re.search(r"SPDX-License-Identifier:\s*([A-Za-z0-9.+-]+)",
                  licence_text)
    if m:
        return {"ok": True, "licence": m.group(1),
                "network_copyleft":
                    m.group(1).startswith("AGPL"),
                "detail_ar": "ترخيص مثبت من ترويسة الملف"}
    if re.search(r"\bMIT License\b", licence_text, re.I):
        return {"ok": True, "licence": "MIT",
                "network_copyleft": False,
                "detail_ar": "MIT من نص الملف"}
    return {"ok": False, "reason": "licence_unverified",
            "detector_label": detector_label,
            "detail_ar": "لا ترخيص مثبت في الملف: «لم أتحقق»"}



def cost_before_spend_gate(estimated_cost, currency,
                           locked_character_sheet,
                           provenance_recorded):
    """التكلفة تُقال قبل صرفها والشخصية مقفلة بورقة مرجع.

    من مسارات Faceless: لا إعادة توليد شخصية مقفلة من
    نص، والتكلفة قبل الصرف، ومصدر كل مقطع مسجل.
    """
    cur = currency.strip().upper() \
        if isinstance(currency, str) else ""
    if not _finite_number(estimated_cost) or estimated_cost < 0 \
            or not re.fullmatch(r"[A-Z]{3}", cur):
        return {"ok": False, "reason": "cost_not_stated",
                "detail_ar": "تكلفة منتهية غير سالبة وعملة "
                             "مسماة قبل الصرف (NaN مرفوض)"}
    if locked_character_sheet is not True:
        return {"ok": False,
                "reason": "character_not_locked"}
    if provenance_recorded is not True:
        return {"ok": False,
                "reason": "provenance_unrecorded"}
    return {"ok": True, "estimated_cost": estimated_cost,
            "currency": cur,
            "detail_ar": "تكلفة معلنة وشخصية مقفلة ومصدر مسجل"}


def popularity_gate(installs, pinned_commit, licence_ok):
    """الشعبية توزيع لا جودة: تثبيت عند التزام مقروء."""
    if not _finite_number(installs) or installs < 0:
        return {"ok": False, "reason": "installs_unverified"}
    if not isinstance(pinned_commit, str) \
            or not pinned_commit.strip():
        return {"ok": False, "reason": "unpinned_install"}
    if licence_ok is not True:
        return {"ok": False, "reason": "licence_unverified"}
    return {"ok": True, "installs": installs,
            "detail_ar": "عدد التثبيت توزيع لا حكم جودة؛ "
                         "التثبيت عند التزام مقروء ساكنًا"}

def delegated_skill_gate(delegate_present, invocation):
    """مهارة مدخل مفوِّضة لا تعمل وحدها ولا تُستدعى تلقائيًا.

    Grill Me ملفها 7 أسطر يفويض grilling (شجرة قرارات)
    وdisable-model-invocation يجعل الاستدعاء بيد
    المستخدم — تركيب المدخل وحده عديم الجدوى، وتحقيق
    قبل التنفيذ لا يبدأ من تلقاء النموذج.
    """
    if delegate_present is not True:
        return {"ok": False, "reason": "delegate_missing",
                "detail_ar": "مهارة مفوِّضة بلا مفوَّض إليها: "
                             "لا تعمل وحدها"}
    if _norm(invocation) != "user_only":
        return {"ok": False,
                "reason": "invocation_not_user_only",
                "detail_ar": "التحقيق يبدأ بكلمة المستخدم "
                             "لا استدعاءً تلقائيًا"}
    return {"ok": True,
            "detail_ar": "مدخل ومفوَّض إليها معًا، "
                         "والاستدعاء بيد المستخدم"}


def proxy_limits_gate(bind_host, key_owner, limits_age_days,
                      prompts_disclosed, max_age_days=30):
    """بروكسي محلي: ربط محلي وحدود متغيرة تُعاد قراءتها.

    FCC على 127.0.0.1:8082 بمفاتيح المستخدم وحدود
    مزوّدين تتغير ونصوص تمر للمزوّد المختار — حدّ
    قُرئ منذ زمن ليس حدًّا معروفًا، ومرور النصوص
    للمزوّد يُقال صراحة قبل التوجيه لا بعده.
    """
    if _norm(bind_host) not in ("127.0.0.1", "localhost", "::1"):
        return {"ok": False, "reason": "bind_not_local"}
    if _norm(key_owner) != "user_own":
        return {"ok": False, "reason": "key_not_users_own"}
    if not _finite_number(limits_age_days) \
            or limits_age_days < 0 \
            or not _finite_number(max_age_days) \
            or max_age_days < 0 \
            or limits_age_days > max_age_days:
        return {"ok": False, "reason": "limits_stale",
                "detail_ar": "حدود المزوّد متغيرة: أعد "
                             "قراءتها قبل الاعتماد عليها"}
    if prompts_disclosed is not True:
        return {"ok": False,
                "reason": "prompts_pass_undisclosed",
                "detail_ar": "النصوص تمر للمزوّد المختار: "
                             "تُقال قبل التوجيه"}
    return {"ok": True,
            "detail_ar": "بروكسي محلي بمفتاحه وحدود حديثة "
                         "ومرور نصوص معلن"}


def commercial_tier_gate(commercial_licence, monetised_line,
                         team_size, free_team_limit):
    """مجاني بلا ترخيص تجاري لا يدخل خط ربح، وحد الفريق يحكم.

    ElevenLabs مجاني 10,000 كريدت بلا ترخيص تجاري
    وStarter ‏$6 بترخيص، وRemotion مجاني لفريق ≤3 —
    «مجاني» بلا تجاري أو فوق حد الفريق تعني مدفوعًا
    فعليًا لخطنا، وتُحسم قبل البناء لا عند النشر.
    """
    if type(commercial_licence) is not bool \
            or type(monetised_line) is not bool:
        return {"ok": False, "reason": "flags_unverified",
                "detail_ar": "أعلام ترخيص/ربح غير صريحة "
                             "(«yes» ليست True) فشل مغلق"}
    if type(team_size) is not int or team_size < 1 \
            or type(free_team_limit) is not int \
            or free_team_limit < 0:
        return {"ok": False, "reason": "team_size_unverified"}
    if team_size > free_team_limit \
            and commercial_licence is not True:
        return {"ok": False,
                "reason": "team_over_free_limit",
                "detail_ar": "فوق حد الفريق المجاني: "
                             "ترخيص مدفوع قبل الاستعمال"}
    if monetised_line is True \
            and commercial_licence is not True:
        return {"ok": False,
                "reason": "free_tier_no_commercial",
                "detail_ar": "مجاني بلا ترخيص تجاري لا "
                             "يدخل خط ربح"}
    return {"ok": True,
            "detail_ar": "ترخيص تجاري مثبت وداخل حد الفريق"}


# --- كتالوج مهارات بمجالات (منشور 28 ديسمبر 2026) ---
# سبب الجديد: الوحدة كانت تفحص مهارة مفردة، والمنشور كتالوج
# 30 مهارة في 10 مجالات وقاعدته «واحدة لا مئة» — فأُضيفت
# بوابات الكتالوج هنا بدل وحدة منفصلة مكررة، ولا قديم يُزال
# لأن بوابات المفردة ما زالت حاكمة على كل مهارة مختارة.

def catalog_claim_gate(claimed_count, listed_count, domains,
                       official_links_verified):
    """ادعاء كتالوج: العدد المعدود يحكم، وروابط تعليق لم تُتحقق."""
    if type(claimed_count) is not int \
            or type(listed_count) is not int \
            or type(domains) is not int \
            or claimed_count < 1 or listed_count < 1 \
            or domains < 1 or domains > listed_count:
        return {"ok": False, "reason": "count_unverified",
                "detail_ar": "عدد الكتالوج «لم أتحقق» بلا عدّ "
                             "فعلي موجب (صفر/نص مرفوض)"}
    if listed_count != claimed_count:
        return {"ok": False, "reason": "count_mismatch",
                "detail_ar": "المُدّعى %d والمعدود %d — المعدود يحكم"
                             % (claimed_count, listed_count)}
    if official_links_verified is not True:
        return {"ok": False, "reason": "links_unverified",
                "detail_ar": "%d مهارة في %d مجالات معدودة، لكن "
                             "روابطها الرسمية «لم أتحقق» فلا "
                             "تثبيت منها" % (listed_count, domains)}
    return {"ok": True,
            "detail_ar": "كتالوج معدود %d في %d مجالات بروابط "
                         "رسمية متحقق منها"
                         % (listed_count, domains)}



def catalog_domain_pick(catalog, domain, problem):
    """اختر مجالًا واحدًا ومشكلة واحدة: بداية واحدة لا الكتالوج كله."""
    if not isinstance(catalog, dict) \
            or not isinstance(domain, str) or not domain.strip():
        return {"ok": False, "reason": "unknown_domain",
                "detail_ar": "كتالوج/مجال غير صالحين"}
    key = domain.strip()
    if key not in catalog:
        lowered = {k.strip().lower(): k for k in catalog
                   if isinstance(k, str)}
        key = lowered.get(key.lower())
    skills = _str_list(catalog.get(key)) if key else None
    if not skills:
        return {"ok": False, "reason": "unknown_domain",
                "detail_ar": "مجال غير موجود في الكتالوج: %s"
                             % domain}
    if not isinstance(problem, str) or not problem.strip():
        return {"ok": False, "reason": "no_problem",
                "detail_ar": "لا مشكلة مسماة = لا اختيار؛ "
                             "المهارة لحل مشكلة لا للتجميع"}
    unique = list(dict.fromkeys(skills))
    return {"ok": True, "domain": key, "starter": unique[0],
            "alternatives": unique[1:3],
            "detail_ar": "ابدأ بواحدة من %s لحل «%s» وجرّبها، "
                         "والباقي بدائل لا تثبيت جماعي"
                         % (key, problem)}

def one_skill_trial_gate(selected_count, permissions_read,
                         sensitive_task, licence_known,
                         official_source):
    """تجربة مهارة واحدة: صلاحيات مقروءة ومهمة غير حساسة أولًا."""
    if type(selected_count) is not int or selected_count != 1:
        return {"ok": False, "reason": "not_one_skill",
                "detail_ar": "مهارة واحدة في التجربة لا %s؛ "
                             "مئة مهارة لا تُستخدم"
                             % selected_count}
    if permissions_read is not True:
        return {"ok": False, "reason": "permissions_unread",
                "detail_ar": "اقرأ ما تفعله المهارة وصلاحياتها "
                             "قبل أي تجربة"}
    if sensitive_task is not False:
        return {"ok": False, "reason": "sensitive_first_task",
                "detail_ar": "أول مهمة غير حساسة؛ الحساسة بعد "
                             "إثبات المهارة"}
    if licence_known is not True or official_source is not True:
        return {"ok": False, "reason": "source_or_licence_unverified",
                "detail_ar": "مصدر رسمي وترخيص معروف قبل التجربة، "
                             "وإلا «لم أتحقق»"}
    return {"ok": True,
            "detail_ar": "تجربة واحدة بصلاحيات مقروءة على مهمة "
                         "غير حساسة من مصدر رسمي"}


def keep_or_remove_gate(used_count, trial_days, benefit_measured,
                        solved_problem):
    """بعد التجربة: نفع مقاس يُبقي، وعدم استخدام يُزيل، بلا تراكم."""
    if type(used_count) is not int or used_count < 0 \
            or type(trial_days) is not int or trial_days < 1:
        return {"ok": False, "reason": "trial_unmeasured",
                "detail_ar": "لا حكم بلا أيام تجربة وعدّ استخدام"}
    if used_count == 0:
        return {"ok": True, "decision": "remove",
                "detail_ar": "لم تُستخدم في %d يومًا: تُزال، "
                             "فالتراكم بلا استخدام هو العيب"
                             % trial_days}
    if benefit_measured is not True:
        return {"ok": False, "reason": "benefit_unmeasured",
                "detail_ar": "استُخدمت %d مرة بلا قياس نفع: "
                             "قِس الوقت/الجودة قبل الإبقاء"
                             % used_count}
    if type(solved_problem) is not bool:
        return {"ok": False, "reason": "solved_unverified",
                "detail_ar": "علم حل المشكلة غير صريح فشل مغلق"}
    if solved_problem is True:
        return {"ok": True, "decision": "keep",
                "detail_ar": "حلّت مشكلتها بنفع مقاس: تبقى، "
                             "والتي بعدها واحدة جديدة"}
    return {"ok": True, "decision": "remove",
            "detail_ar": "استُخدمت وقِيست ولم تحل المشكلة: "
                         "تُزال وتُجرَّب بديلتها وحدها"}



def own_skill_first_gate(domain, existing_own):
    """عندنا مهارة خاصة بالمجال؟ تُستخدم هي قبل أي تثبيت خارجي."""
    own = _str_list(existing_own)
    if own is None or not isinstance(domain, str) \
            or not domain.strip():
        return {"ok": False, "decision": "unverified",
                "detail_ar": "مهاراتنا قائمة أسماء صريحة، "
                             "النص ليس قائمة ولا يعدّ حروفًا"}
    if own:
        return {"ok": True, "decision": "use_own",
                "detail_ar": "مجال %s عندنا فيه %s: تُستخدم "
                             "الخاصة ولا تثبيت خارجي"
                             % (domain, "، ".join(own))}
    return {"ok": True, "decision": "gap_named",
            "detail_ar": "مجال %s بلا مهارة خاصة: فجوة مسماة، "
                         "تُبنى من الصفر أو تُجرَّب واحدة "
                         "ببوابة التجربة" % domain}
