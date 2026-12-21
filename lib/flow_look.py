#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مظهر قريب من Flow بأدوات محلية مجانية — بلا توليد فيديو.

Flow يبيع ثلاث حاجات: مشهد سينمائي (عدسة/إضاءة/عمق)،
استمرارية شخصية عبر المشاهد، وتدرج لوني موحد. الجزء
التوليدي الحقيقي (حركة أجساد/شفاه) غير عملي محليًا على
CPU، لكن الباقي يُقارَب محليًا:

- ``character_bible``: ورقة استمرارية ثابتة (وجه/شعر/ملابس/
  علامة) تُحقن حرفيًا في برومبت كل مشهد فلا تتغير الشخصية.
- ``scene_prompt``: برومبت مشهد سينمائي (عدسة 35مم، إضاءة
  عملية من مصدر داخل المشهد، عمق ميدان ضحل، وجه في الثلث
  العلوي، نص أسفل الصورة فقط) فوق ورقة الاستمرارية.
- ``ffmpeg_filter``: سلسلة تدرج سينمائي محلية — توازن لوني
  دافئ/بارد، منحنى تباين، هالة ضوئية خفيفة (halation)،
  حبيبات فيلم، تظليل حواف، وحدة معتدلة — على صور ثابتة
  كما قرر المستخدم (لا حركة).
- ``apply_look``: تطبيق السلسلة على مقطع بffmpeg محليًا.

بلا شبكة وبلا كوكيز وبلا دفع.
"""
import subprocess


class FlowLookError(ValueError):
    """خطأ مدخل مظهر Flow (رسالته عربية)."""


def character_bible(name, face, hair, clothes, mark=""):
    """ورقة استمرارية شخصية ثابتة تُحقن في كل مشهد."""
    for label, value in (("الاسم", name), ("الوجه", face),
                         ("الشعر", hair), ("الملابس", clothes)):
        if not str(value or "").strip():
            raise FlowLookError("ورقة الاستمرارية ناقصة: %s" % label)
    parts = ["same character in every scene: %s" % name,
             "face: %s" % face, "hair: %s" % hair,
             "wearing exactly: %s" % clothes]
    if str(mark or "").strip():
        parts.append("distinguishing mark: %s" % mark)
    parts.append("identical face, age and build across all scenes, "
                 "do not redesign the character")
    return ", ".join(parts)


def scene_prompt(bible, scene, lighting="warm practical light from a "
                 "window in the scene, soft shadows",
                 lens="35mm lens, shallow depth of field"):
    """برومبت مشهد سينمائي فوق ورقة الاستمرارية."""
    if not str(bible or "").strip():
        raise FlowLookError("برومبت المشهد بلا ورقة استمرارية")
    if not str(scene or "").strip():
        raise FlowLookError("وصف المشهد فارغ")
    return ("vertical 9:16 cinematic photorealistic still, %s. "
            "Scene: %s. Lighting: %s. Camera: %s, face readable in "
            "the upper third, calm negative space in the lower third "
            "for captions, no text in the image, film still, "
            "natural skin texture, muted warm palette"
            % (bible, scene, lighting, lens))


def ffmpeg_filter(grain=6, vignette=0.35, halation=0.12):
    """سلسلة فلتر تدرج سينمائي محلية لصور ثابتة."""
    if not (0 <= grain <= 20):
        raise FlowLookError("حبيبات الفيلم خارج النطاق 0..20")
    if not (0 <= vignette <= 1):
        raise FlowLookError("تظليل الحواف خارج النطاق 0..1")
    if not (0 <= halation <= 0.5):
        raise FlowLookError("الهالة الضوئية خارج النطاق 0..0.5")
    base = ("colorbalance=rs=.06:gs=.01:bs=-.06:rh=.04:bh=-.04,"
            "curves=all='0/0.02 0.25/0.22 0.5/0.52 0.75/0.78 1/0.98',"
            "eq=saturation=0.94:contrast=1.05")
    if halation:
        base = ("split[a][b];[b]gblur=sigma=18,eq=brightness=0.06[hal];"
                "[a][hal]blend=all_mode=screen:all_opacity=%.2f,%s"
                % (halation, base))
    tail = []
    if grain:
        tail.append("noise=alls=%d:allf=t" % grain)
    if vignette:
        tail.append("vignette=angle=%.3f" % (vignette * 0.9))
    tail.append("unsharp=5:5:0.45:5:5:0.0")
    return base + "," + ",".join(tail)


def apply_look(src, dst, seconds=None, **kw):
    """طبّق المظهر على مقطع محليًا؛ الصوت يُنسخ كما هو."""
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", src]
    if seconds:
        cmd += ["-t", str(seconds)]
    cmd += ["-vf", ffmpeg_filter(**kw), "-c:a", "copy",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", dst]
    proc = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                          timeout=600)
    if proc.returncode:
        raise FlowLookError("فشل تطبيق المظهر: %s"
                            % proc.stderr.strip()[-300:])
    return dst


# --- أنماط Flow من التحليل الساكن (2026-12-17) ---
# مصدرها تقاريرنا الساكنة (flow-eval) لا كود Flow ولا
# خوادمه: مكونات/إطارات/شخصيات @Name/Scenebuilder/
# History/أرصدة/تأكيد قبل التوليد/دفعات/تمديد/تحرير.
import hashlib
import os
import re

CREDIT_PER_CLIP = {"lite": 10, "fast": 20, "quality": 100}
DAILY_CREDIT_CAP = 50
MAX_INGREDIENTS = 7
MAX_EDIT_ROUNDS = 3


def _fp(text):
    return hashlib.sha256(str(text).encode("utf-8")).hexdigest()[:16]


def prompt_lint(prompt):
    """فحص برومبت بصيغة Flow: موضوع/فعل/بيئة/إضاءة/كاميرا."""
    p = str(prompt or "")
    low = p.lower()
    checks = {
        "subject": bool(re.search(r"character|man|woman|boy|girl|"
                                  r"person|elder|child", low)),
        "environment": bool(re.search(r"scene|room|street|market|"
                                      r"house|village|desert|sea", low)),
        "lighting": "light" in low or "shadow" in low,
        "camera": bool(re.search(r"lens|camera|shot|close-up|"
                                 r"wide", low)),
        "no_text": "no text" in low,
        "caption_space": "lower third" in low,
        "english": not re.search(r"[\u0600-\u06FF]", p),
    }
    missing = [k for k, v in checks.items() if not v]
    return {"ok": not missing, "checks": checks, "missing": missing}


def ingredients_plan(refs):
    """مكونات مرجعية (شخصية/غرض/نمط) حتى 7 — محلية فقط."""
    refs = list(refs or [])
    if len(refs) > MAX_INGREDIENTS:
        raise FlowLookError("المكونات أكثر من %d" % MAX_INGREDIENTS)
    out = []
    for r in refs:
        role = (r or {}).get("role") or "character"
        if role not in ("character", "object", "style"):
            raise FlowLookError("دور مكون غير معروف: %s" % role)
        path = (r or {}).get("path") or ""
        out.append({"role": role, "path": path,
                    "exists": bool(path and os.path.isfile(path))})
    return {"refs": out, "count": len(out),
            "all_local": all(x["exists"] for x in out)}


def frames_plan(first_frame, last_frame=None):
    """إطار أول (وآخر اختياري) لربط مقطعين متجاورين."""
    if not str(first_frame or "").strip():
        raise FlowLookError("إطار البداية مفقود")
    return {"first": first_frame, "last": last_frame or None,
            "chained": bool(last_frame)}


def character_entry(name, bible, face_ref="", body_ref="",
                    traits=""):
    """شخصية قابلة لإعادة الاستخدام تُستدعى بـ@Name."""
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", str(name or "")):
        raise FlowLookError("اسم شخصية غير صالح لـ@Name: %s" % name)
    if not str(bible or "").strip():
        raise FlowLookError("شخصية بلا ورقة استمرارية")
    return {"name": name, "mention": "@" + name, "bible": bible,
            "face_ref": face_ref, "body_ref": body_ref,
            "traits": traits,
            "complete": bool(face_ref and body_ref)}


def resolve_mentions(prompt, registry):
    """استبدل @Name بورقة استمرارية الشخصية؛ مجهول = خطأ."""
    reg = {c["name"]: c for c in registry or []}

    def sub(m):
        name = m.group(1)
        if name not in reg:
            raise FlowLookError("شخصية غير مسجلة: @%s" % name)
        return reg[name]["bible"]
    return re.sub(r"@([A-Za-z][A-Za-z0-9_]*)", sub, str(prompt))


def scene_builder(clips):
    """Scenebuilder محلي: ترتيب/قص/مدة كلية، مسار واحد."""
    out, cursor = [], 0.0
    for i, c in enumerate(clips or []):
        dur = float((c or {}).get("duration") or 0)
        trim = float((c or {}).get("trim") or 0)
        if dur <= 0 or trim < 0 or trim >= dur:
            raise FlowLookError("مقطع %d بمدة/قص غير صالح" % i)
        eff = dur - trim
        out.append({"index": i, "start": round(cursor, 3),
                    "duration": round(eff, 3),
                    "prompt": (c or {}).get("prompt") or ""})
        cursor += eff
    return {"clips": out, "total_seconds": round(cursor, 3),
            "single_track": True}


def history_append(history, prompt, output=""):
    """History: نسخة جديدة دائمًا، لا كتابة فوق الأصل."""
    hist = list(history or [])
    entry = {"version": len(hist) + 1, "prompt": prompt,
             "output": output, "fingerprint": _fp(prompt)}
    return hist + [entry]


def credit_budget(clips, model="lite", variants=1):
    """حساب أرصدة Flow وسقف اليوم قبل أي إنفاق."""
    if model not in CREDIT_PER_CLIP:
        raise FlowLookError("موديل غير معروف: %s" % model)
    if int(clips) < 0 or int(variants) < 1:
        raise FlowLookError("عدد مقاطع/تنويعات غير صالح")
    total = int(clips) * int(variants) * CREDIT_PER_CLIP[model]
    return {"model": model, "clips": int(clips),
            "variants": int(variants), "credits": total,
            "daily_cap": DAILY_CREDIT_CAP,
            "within_cap": total <= DAILY_CREDIT_CAP,
            "free_local_credits": 0}


def confirm_gate(budget, confirmed=False):
    """تأكيد قبل التوليد: بلا تأكيد لا إنفاق أرصدة."""
    if budget.get("credits", 0) and not confirmed:
        return {"allowed": False,
                "reason": "يحتاج تأكيدًا قبل إنفاق %d رصيدًا"
                          % budget["credits"]}
    if not budget.get("within_cap", True):
        return {"allowed": False,
                "reason": "تجاوز سقف %d رصيدًا/يوم" % DAILY_CREDIT_CAP}
    return {"allowed": True, "reason": "مؤكد وضمن السقف"}


def batch_variants(base_prompt, variations):
    """دفعة تنويعات ببصمة لكل تنويعة بلا تكرار."""
    seen, out = set(), []
    for v in variations or []:
        p = "%s; variation: %s" % (base_prompt, v)
        fp = _fp(p)
        if fp in seen:
            continue
        seen.add(fp)
        out.append({"prompt": p, "fingerprint": fp})
    return out


def extend_plan(clip_seconds, add_seconds, refs=0):
    """تمديد Omni: إضافة 3–10 ثوانٍ حتى 3 مراجع."""
    if not (3 <= float(add_seconds) <= 10):
        raise FlowLookError("التمديد خارج 3..10 ثوانٍ")
    if int(refs) > 3:
        raise FlowLookError("مراجع التمديد أكثر من 3")
    return {"from": float(clip_seconds),
            "add": float(add_seconds),
            "total": float(clip_seconds) + float(add_seconds),
            "refs": int(refs)}


def edit_plan(mode, rounds=1):
    """تحرير إدراج/حذف/كاميرا حتى 3 جولات حوارية."""
    if mode not in ("insert", "delete", "camera"):
        raise FlowLookError("وضع تحرير غير معروف: %s" % mode)
    if not (1 <= int(rounds) <= MAX_EDIT_ROUNDS):
        raise FlowLookError("جولات التحرير خارج 1..3")
    return {"mode": mode, "rounds": int(rounds)}


def export_check(probe):
    """مطابقة مخرجات Flow: 720×1280 ومدة مقطع معقولة."""
    probe = probe or {}
    w, h = probe.get("width"), probe.get("height")
    dur = probe.get("duration")
    errors = []
    if (w, h) != (720, 1280):
        errors.append("الأبعاد %s×%s لا 720×1280" % (w, h))
    if dur is not None and not (0 < float(dur) <= 15):
        errors.append("مدة مقطع Flow خارج 0..15: %s" % dur)
    return {"ok": not errors, "errors": errors}


def project_manifest(title, characters=None, scenes=None,
                     history=None):
    """بيان مشروع واحد: شخصيات ومشاهد وسجل ببصمة."""
    manifest = {"title": title,
                "characters": list(characters or []),
                "scenes": scenes or {},
                "history": list(history or [])}
    manifest["fingerprint"] = _fp(repr(sorted(
        (k, repr(v)) for k, v in manifest.items())))
    return manifest


# --- أنماط الكوكيز والتشغيل الخارجي، ببدائل آمنة (2026-12-17) ---
# المفيد تشغيليًا في أدوات الجلسة/الأتمتة هو: استمرارية
# مشروع، طابور مهام، استئناف، منع تكرار الإنفاق، polling،
# إعادة محاولة محدودة، تنزيل منظم، وسجل تدقيق. كلها هنا
# محلية/تصريحية: لا كوكيز حساب، لا جلسة متصفح، لا واجهة
# داخلية، ولا تشغيل أداة خارجية على حساب المستخدم.
_SECRET_KEY_RE = re.compile(
    r"(cookie|session|authorization|bearer|password|passwd|"
    r"access[_-]?token|refresh[_-]?token|api[_-]?key|secret)",
    re.I)
_SECRET_TEXT_RE = re.compile(
    r"((?:set-)?cookie|authorization|x-api-key|api[_-]?key|"
    r"access[_-]?token|refresh[_-]?token|password|secret)"
    r"(\s*[:=]\s*)([^\s;,]+(?:[;,]\s*[^\s;,=]+=[^\s;,]+)*)",
    re.I)
_BEARER_RE = re.compile(r"\bbearer\s+[A-Za-z0-9._~+/=-]+", re.I)
_JOB_STATES = ("planned", "queued", "running", "polling",
               "succeeded", "failed", "cancelled")
_JOB_TRANSITIONS = {
    "planned": {"queue": "queued", "cancel": "cancelled"},
    "queued": {"start": "running", "cancel": "cancelled"},
    "running": {"poll": "polling", "succeed": "succeeded",
                "fail": "failed", "cancel": "cancelled"},
    "polling": {"poll": "polling", "succeed": "succeeded",
                "fail": "failed", "cancel": "cancelled"},
    "failed": {"retry": "queued", "cancel": "cancelled"},
    "succeeded": {},
    "cancelled": {},
}


def redact_secrets(value):
    """نقّح الكوكيز/التوكنات من نص أو بنية قبل الحفظ/العرض.

    لا تُعاد القيمة الأصلية أبدًا؛ أسماء الحقول الحساسة
    وحدها قد تظهر ليعرف المشغّل سبب الحجب.
    """
    if isinstance(value, dict):
        return {k: ("[محجوب]" if _SECRET_KEY_RE.search(str(k))
                    else redact_secrets(v))
                for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact_secrets(v) for v in value]
    text = str(value)
    text = _BEARER_RE.sub("Bearer [محجوب]", text)
    return _SECRET_TEXT_RE.sub(
        lambda m: "%s%s[محجوب]" % (m.group(1), m.group(2)), text)


def cookie_input_gate(payload):
    """ارفض أي مدخل يحمل كوكيز/جلسة/توكنًا بدل تخزينه.

    البوابة تفحص أسماء الحقول وأنماط الترويسات فقط، ولا
    تطبع القيم. النص العادي الذي يذكر كلمة «كوكيز» بلا
    قيمة سرية لا يُرفض.
    """
    hits = []

    def walk(item, path=""):
        if isinstance(item, dict):
            for key, val in item.items():
                here = "%s.%s" % (path, key) if path else str(key)
                if _SECRET_KEY_RE.search(str(key)):
                    hits.append(here)
                else:
                    walk(val, here)
        elif isinstance(item, (list, tuple)):
            for i, val in enumerate(item):
                walk(val, "%s[%d]" % (path, i))
        elif isinstance(item, str):
            if _SECRET_TEXT_RE.search(item) or _BEARER_RE.search(item):
                hits.append(path or "text")

    walk(payload)
    return {"allowed": not hits, "blocked_fields": hits,
            "cookies_accepted": False,
            "reason": ("مدخل يحمل كوكيز/جلسة/سرًا — مرفوض"
                       if hits else "لا كوكيز ولا أسرار في المدخل")}


def local_session_plan(project, checkpoint=None):
    """بديل الجلسة: مساحة مشروع محلية معزولة ونقطة استئناف.

    «الاستمرارية» تأتي من بيان/بصمة محليين، لا من كوكيز
    حساب. بصمة الاستئناف معرف محتوى لا سرّ دخول.
    """
    title = str(project or "").strip()
    if not title:
        raise FlowLookError("جلسة محلية بلا عنوان مشروع")
    namespace = "flow-local-" + _fp(title)
    return {
        "mode": "local_only", "project": title,
        "namespace": namespace,
        "storage": "workspace_manifest",
        "checkpoint": checkpoint or None,
        "resume_fingerprint": _fp("%s|%s" % (namespace, checkpoint)),
        "cookies_used": False, "browser_profile_used": False,
        "account_session_used": False,
        "expiry_policy": "إعادة فحص المدخلات عند كل استئناف",
        "isolation": "مشروع واحد لكل مساحة محلية",
    }


def external_job_queue(prompts, model="lite", max_parallel=1,
                       max_attempts=3):
    """طابور مهام تصريحي بمفاتيح منع تكرار وحد توازٍ/محاولات.

    إنشاء الطابور لا يشغّل شيئًا ولا ينفق رصيدًا؛ كل وظيفة
    تبدأ ``planned`` وبوابة الإنفاق منفصلة عن التخطيط.
    """
    if model not in CREDIT_PER_CLIP:
        raise FlowLookError("موديل غير معروف: %s" % model)
    if not (1 <= int(max_parallel) <= 4):
        raise FlowLookError("التوازي خارج 1..4")
    if not (1 <= int(max_attempts) <= 5):
        raise FlowLookError("المحاولات خارج 1..5")
    jobs, seen = [], set()
    for prompt in prompts or []:
        text = str(prompt or "").strip()
        if not text:
            raise FlowLookError("وظيفة ببرومبت فارغ")
        key = _fp("%s|%s" % (model, text))
        if key in seen:
            continue
        seen.add(key)
        jobs.append({
            "index": len(jobs), "prompt": text, "model": model,
            "idempotency_key": key, "state": "planned",
            "attempts": 0, "max_attempts": int(max_attempts),
            "credits_if_run": CREDIT_PER_CLIP[model],
            "dry_run": True, "external_run": False,
        })
    budget = credit_budget(len(jobs), model)
    return {"jobs": jobs, "count": len(jobs),
            "max_parallel": int(max_parallel),
            "rate_policy": "وظيفة واحدة افتراضيًا؛ 429 توقف صلب",
            "budget_if_run": budget,
            "confirm_gate": confirm_gate(budget, confirmed=False),
            "cookies_used": False, "external_run": False}


def job_transition(job, event):
    """آلة حالات وظيفة: انتقالات صريحة ونجاح نهائي لا يُعاد."""
    current = dict(job or {})
    state = current.get("state") or "planned"
    if state not in _JOB_STATES:
        raise FlowLookError("حالة وظيفة غير معروفة: %s" % state)
    nxt = _JOB_TRANSITIONS[state].get(event)
    if not nxt:
        raise FlowLookError(
            "انتقال غير مسموح: %s --%s" % (state, event))
    if event == "retry" and int(current.get("attempts") or 0) >= int(
            current.get("max_attempts") or 1):
        raise FlowLookError("استُنفدت محاولات الوظيفة")
    if event == "start":
        current["attempts"] = int(current.get("attempts") or 0) + 1
    current["state"] = nxt
    current["last_event"] = event
    return current


def retry_schedule(attempt, seed="", base_seconds=5,
                   cap_seconds=120):
    """تأخير إعادة محاولة أسي محدود مع اهتزاز حتمي من البصمة."""
    attempt = int(attempt)
    if attempt < 1:
        raise FlowLookError("رقم محاولة غير صالح")
    if base_seconds <= 0 or cap_seconds < base_seconds:
        raise FlowLookError("حدود تأخير غير صالحة")
    delay = min(cap_seconds, base_seconds * (2 ** (attempt - 1)))
    jitter = int(_fp("%s|%d" % (seed, attempt))[:4], 16) % 5
    return {"attempt": attempt,
            "delay_seconds": min(cap_seconds, delay + jitter),
            "cap_seconds": cap_seconds,
            "stop_on_429": True,
            "respect_retry_after": True}


def poll_plan(timeout_seconds=900):
    """خطة انتظار نتيجة بلا ضرب الخادم: فترات متباعدة وتوقف."""
    if not (60 <= int(timeout_seconds) <= 3600):
        raise FlowLookError("مهلة الانتظار خارج 60..3600 ثانية")
    return {"intervals_seconds": [5, 10, 20, 40, 60, 60],
            "timeout_seconds": int(timeout_seconds),
            "stop_states": ["succeeded", "failed", "cancelled"],
            "on_429": "توقف صلب واحترام Retry-After",
            "on_auth_error": "توقف وإبلاغ المستخدم؛ لا كوكيز بديلة"}


def resume_plan(jobs, completed_keys=None):
    """استئناف آمن: تخطَّ الناجح، أعد الفاشل ضمن الحد فقط."""
    completed = set(completed_keys or [])
    skip, retry, blocked, pending = [], [], [], []
    for job in jobs or []:
        key = (job or {}).get("idempotency_key") or ""
        state = (job or {}).get("state") or "planned"
        if state == "succeeded" or key in completed:
            skip.append(key)
        elif state == "failed":
            if int(job.get("attempts") or 0) < int(
                    job.get("max_attempts") or 1):
                retry.append(key)
            else:
                blocked.append(key)
        elif state == "cancelled":
            blocked.append(key)
        else:
            pending.append(key)
    return {"skip_completed": skip, "retry": retry,
            "pending": pending, "blocked": blocked,
            "duplicate_spend_prevented": bool(skip)}


def download_manifest(jobs, out_dir="flow-downloads"):
    """تنزيل منظم: أسماء حتمية وفحص أبعاد/بصمة قبل القبول."""
    root = str(out_dir or "").strip().strip("/")
    if not root or ".." in root.split("/"):
        raise FlowLookError("مجلد تنزيل غير آمن")
    files = []
    for job in jobs or []:
        key = (job or {}).get("idempotency_key") or _fp(
            (job or {}).get("prompt") or "")
        files.append({
            "job_key": key,
            "path": "%s/scene-%03d-%s.mp4" % (
                root, int(job.get("index") or 0) + 1, key[:8]),
            "expected_width": 720, "expected_height": 1280,
            "checksum_required": True,
            "overwrite_policy": "لا كتابة فوق بصمة مختلفة",
        })
    return {"files": files, "count": len(files),
            "verify_before_accept": True}


def external_operation_gate(interface="local", confirmed=False,
                            budget=None, dry_run_completed=True,
                            owner_present=False):
    """بوابة أي تشغيل خارجي: رسمي/يدوي فقط وبشروط مجتمعة.

    الكوكيز والجلسات والواجهات الداخلية وتجاوز الكابتشا
    مرفوضة دائمًا، حتى مع تأكيد المستخدم؛ البديل الآمن
    محلي أو واجهة رسمية بمفتاح من الخزنة أو تنفيذ يدوي
    من صاحب الحساب نفسه.
    """
    interface = str(interface or "").lower()
    forbidden = {"cookies", "cookie", "browser_session",
                 "browser_profile", "internal_api", "gflow",
                 "captcha_bypass", "stealth"}
    if interface in forbidden:
        return {"allowed": False, "interface": interface,
                "reason": "كوكيز/جلسة/واجهة داخلية مرفوضة دائمًا",
                "safe_alternative": "local أو official_api أو manual_user"}
    if interface == "local":
        return {"allowed": True, "interface": interface,
                "reason": "تشغيل محلي بلا حساب ولا كوكيز"}
    if interface not in ("official_api", "manual_user"):
        return {"allowed": False, "interface": interface,
                "reason": "واجهة غير معروفة/غير رسمية",
                "safe_alternative": "local أو official_api أو manual_user"}
    budget = budget or credit_budget(0)
    reasons = []
    if not confirmed:
        reasons.append("لا تأكيد صريح")
    if not dry_run_completed:
        reasons.append("لا dry-run مكتمل")
    if not budget.get("within_cap", False):
        reasons.append("خارج سقف الأرصدة اليومي")
    if interface == "manual_user" and not owner_present:
        reasons.append("صاحب الحساب غير حاضر للتنفيذ اليدوي")
    return {"allowed": not reasons, "interface": interface,
            "reason": "؛ ".join(reasons) if reasons else
                      "واجهة رسمية/يدوية مؤكدة وضمن السقف",
            "cookies_used": False}


def audit_event(event, details=None, at=""):
    """سجل تدقيق منقّح ببصمة؛ لا أسرار ولا قيم كوكيز."""
    clean = redact_secrets(details or {})
    body = {"event": str(event or "event"), "at": str(at or ""),
            "details": clean}
    body["fingerprint"] = _fp(repr(sorted(
        (k, repr(v)) for k, v in body.items())))
    return body


def safe_external_ops_plan(prompts, project="daily-flow",
                           model="lite"):
    """حزمة الأنماط الآمنة موصولة بخطة اليوم بلا تشغيل خارجي."""
    queue = external_job_queue(prompts, model=model)
    return {
        "session": local_session_plan(project),
        "queue": queue,
        "poll": poll_plan(),
        "resume": resume_plan(queue["jobs"]),
        "downloads": download_manifest(queue["jobs"]),
        "local_gate": external_operation_gate("local"),
        "external_gate": external_operation_gate(
            "official_api", confirmed=False,
            budget=queue["budget_if_run"],
            dry_run_completed=True),
        "cookie_gate": cookie_input_gate({"prompts": list(prompts or [])}),
        "cookies_used": False, "external_run": False,
        "account_touched": False,
        "detail_ar": "تشغيل آمن: جلسة محلية وطابور %d وظيفة "
                     "قابل للاستئناف، بلا كوكيز ولا تشغيل خارجي"
                     % queue["count"],
    }


def daily_flow_plan(segments, title=""):
    """خطة Flow لليومي: برومبتات مفحوصة وبناء مشاهد وميزانية.

    صور ثابتة محليًا (إلغاء التحرك) فالأرصدة صفر؛ تقدير
    Flow يُحسب للمقارنة وبوابة التأكيد تمنع أي إنفاق.
    """
    segs = list(segments or [])
    bible = character_bible(
        "hero", "consistent face from the story cast",
        "consistent hair", "consistent clothes")
    prompts, clips, warnings = [], [], []
    for i, s in enumerate(segs):
        text = (s or {}).get("text") or ""
        p = scene_prompt(bible, "story scene %d: %s" % (
            i + 1,
            "the hero in a village house" if text else "scene"))
        lint = prompt_lint(p)
        if not lint["ok"]:
            warnings.append("برومبت ناقص: %s"
                            % ",".join(lint["missing"]))
        prompts.append(p)
        start = float((s or {}).get("start") or 0)
        end = float((s or {}).get("end") or start + 8)
        clips.append({"duration": max(0.1, end - start),
                      "prompt": p})
    built = scene_builder(clips) if clips else {
        "clips": [], "total_seconds": 0, "single_track": True}
    budget = credit_budget(len(clips), "lite")
    gate = confirm_gate(budget, confirmed=False)
    safe_ops = safe_external_ops_plan(
        prompts, project=title or "daily-flow")
    return {"measured": bool(segs), "ok": True,
            "prompts": len(prompts), "scene_builder": built,
            "flow_credit_estimate": budget,
            "confirm_gate": gate, "local_credits": 0,
            "safe_external_ops": safe_ops,
            "cookies_used": False, "external_run": False,
            "warnings": warnings,
            "detail_ar": "خطة Flow محلية: %d مشهدًا، أرصدة "
                         "محلية 0 (تقدير Flow %d، بوابة تأكيد)؛ %s"
                         % (len(clips), budget["credits"],
                            safe_ops["detail_ar"])}
