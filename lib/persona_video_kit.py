# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة شخصية وفيديو — أنماط nuwa-skill وmuse-video-prompt من الصفر.

المصدران (قراءة عامة فقط، بلا تثبيت وبلا نسخ كود؛ كلاهما MIT):
nuwa-skill يقطّر طريقة تفكير شخص من مصادر علنية في خمس طبقات
(تعبير/نماذج ذهنية/قواعد قرار/محظورات/حدود صدق) مع فصل الاقتباس
عن الاستنتاج، وmuse-video-prompt-skill يبني برومبت فيديو سداسي
الأجزاء (مدة وإطار/شخصية/مشهد/نبضات موقوتة/كاميرا/صوت/قيود)
مع استمرارية بين المقاطع وفحص فريمات بعد التوليد وتوثيق الانحراف.

البديل الأصلي لخط قصص عربية 50–60 ثانية، ببوابات صارمة:
- ملف شخصية/خبير من مصادر علنية موثقة فقط (رابط + نوع مصدر)،
  وكل ادعاء موسوم: حقيقة (بمصدر إلزامي) / رأي منسوب / استنتاج
  موسوم لا يُقدَّم كاقتباس. الاقتباس الحرفي بمصدر فقط.
- رفض الانتحال: تقليد صوت أو أسلوب أو هوية شخص حي بلا إثبات
  إذن مكتوب يُرفض عند الإنشاء، لا تحذيرًا لاحقًا. الاستلهام
  العام (سمات مجردة بلا اسم ولا شبه) مسار منفصل معلن.
- حدود صدق إلزامية قبل الجاهزية (ما لا يعرفه الملف/لقطة زمنية).
- خطة لقطات باستمرارية مقفلة: وصف الشخصية والملابس والإضاءة
  نص واحد ثابت يُحقن حرفيًا في كل برومبت (بصمته محسوبة)،
  وعمودي 9:16 ووجه ظاهر ولا نص داخل الصورة، والكتابة أسفل
  فقط في المونتاج لا داخل التوليد.
- فحص فريمات بعد التوليد لكل لقطة: وجه/ملابس/إضاءة/لا نص/
  عمودي/كتابة أسفل — لقطة بلا فحص أو فاشلة تمنع «جاهز للنشر»
  وتخرج في قائمة إعادة التوليد مع ملاحظة الانحراف.

حالة JSON محلية واحدة، بلا شبكة وبلا توليد؛ الوقت يُحقن (epoch).
واجهة CLI عربية على نمط lib/goal_loop.py: كلاس بحالة ملف،
أفعال init/source/claim/trait/plan/shot/prompts/frame/show،
وrender_ar لعرض عربي — التوصيل في studio.py عند المنسّق.
"""
import hashlib
import json
import os

ACTIONS = ("init", "source", "claim", "trait", "plan", "shot",
           "prompts", "frame", "show")
PURPOSES = ("character", "expert_view", "inspired", "impersonate")
SOURCE_KINDS = ("book", "interview", "article", "lecture",
                "official", "post", "critic")
CLAIM_TYPES = ("fact", "opinion", "inference")
TRAIT_LAYERS = ("expression", "mental_model", "heuristic",
                "anti_pattern", "limit")
FRAME_CHECKS = ("face_visible", "wardrobe_match", "lighting_match",
                "no_text_in_image", "vertical", "caption_bottom")
MIN_TOTAL, MAX_TOTAL = 50.0, 60.0
MIN_SHOT, MAX_SHOT = 3.0, 15.0
ASPECT = "9:16 vertical 1080x1920"
RESTRICTIONS = ("face clearly visible, no text in image, "
                "no captions, no watermark, no logo; Arabic "
                "caption added in edit at the bottom only")


class PersonaError(ValueError):
    pass


def _text(value, what):
    value = str(value or "").strip()
    if not value:
        raise PersonaError("%s مطلوب" % what)
    return value


def parse_source(text):
    """«عنوان|رابط|نوع» → dict مصدر (للتوصيل CLI)."""
    parts = [p.strip() for p in str(text).split("|")]
    if len(parts) != 3:
        raise PersonaError("المصدر بصيغة عنوان|رابط|نوع: %r" % text)
    return {"title": parts[0], "url": parts[1], "kind": parts[2]}


def parse_claim(text):
    """«نوع|نص|عنوان مصدر» → dict ادعاء (المصدر اختياري للاستنتاج)."""
    parts = [p.strip() for p in str(text).split("|")]
    if len(parts) not in (2, 3):
        raise PersonaError(
            "الادعاء بصيغة نوع|نص[|عنوان مصدر]: %r" % text)
    return {"claim_type": parts[0], "text": parts[1],
            "source": parts[2] if len(parts) == 3 else ""}


class PersonaVideoKit:
    def __init__(self, path):
        self.path = os.path.expanduser(path)
        self.data = None
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if not isinstance(loaded, dict) or "persona" not in loaded:
                raise PersonaError("ملف عدّة تالف: %s" % self.path)
            self.data = loaded

    # -- داخلي --------------------------------------------------
    def _require(self):
        if self.data is None:
            raise PersonaError("لا ملف بعد — ابدأ بـinit")

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    def _source_titles(self):
        return {s["title"] for s in self.data["sources"]}

    # -- ملف الشخصية --------------------------------------------
    def init(self, name, now, purpose="character", living=False,
             consent="", voice_clone=False, style_mimic=False,
             domain=""):
        if self.data is not None:
            raise PersonaError(
                "ملف قائم أصلًا — ملف جديد لشخصية جديدة")
        name = _text(name, "اسم الشخصية")
        if purpose not in PURPOSES:
            raise PersonaError("الغرض واحد من %s: %r"
                               % ("/".join(PURPOSES), purpose))
        consent = str(consent or "").strip()
        # بوابة الانتحال: شخص حي + هوية/صوت/أسلوب بلا إذن = رفض.
        mimics = purpose == "impersonate" or voice_clone \
            or style_mimic
        if living and mimics and not consent:
            raise PersonaError(
                "مرفوض: تقليد هوية/صوت/أسلوب شخص حي بلا إثبات "
                "إذن مكتوب — البديل expert_view (عرض آراء علنية "
                "منسوبة) أو inspired (سمات مجردة بلا شبه)")
        if purpose == "impersonate" and not consent:
            raise PersonaError(
                "الانتحال يحتاج إثبات إذن مكتوبًا حتى لغير الأحياء "
                "(حقوق ورثة/جهة) — أو غيّر الغرض")
        self.data = {
            "persona": {
                "name": name, "purpose": purpose,
                "living": bool(living), "consent": consent,
                "voice_clone": bool(voice_clone),
                "style_mimic": bool(style_mimic),
                "domain": str(domain or "").strip(),
                "created_at": float(now),
            },
            "sources": [], "claims": [], "traits": [],
            "plan": None, "shots": [], "frame_checks": {},
        }
        self._save()
        return self.show(now)

    def add_source(self, title, url, kind, now):
        self._require()
        title = _text(title, "عنوان المصدر")
        url = _text(url, "رابط المصدر")
        if not url.startswith(("https://", "http://")):
            raise PersonaError(
                "مصادر علنية موثقة فقط برابط http(s): %r" % url)
        if kind not in SOURCE_KINDS:
            raise PersonaError(
                "نوع المصدر واحد من %s (لا خاص/مسرب/محادثات): %r"
                % ("/".join(SOURCE_KINDS), kind))
        if title in self._source_titles():
            raise PersonaError("مصدر مكرر العنوان: %s" % title)
        self.data["sources"].append(
            {"title": title, "url": url, "kind": kind,
             "accessed_at": float(now)})
        self._save()
        return self.show(now)

    def add_claim(self, claim_type, text, now, source="",
                  quote=False):
        self._require()
        text = _text(text, "نص الادعاء")
        if claim_type not in CLAIM_TYPES:
            raise PersonaError("نوع الادعاء واحد من %s: %r"
                               % ("/".join(CLAIM_TYPES), claim_type))
        source = str(source or "").strip()
        if claim_type in ("fact", "opinion") and not source:
            raise PersonaError(
                "%s بلا مصدر مرفوض — الحقيقة والرأي المنسوب "
                "يحتاجان مصدرًا علنيًا مسجلًا"
                % ("الحقيقة" if claim_type == "fact" else "الرأي"))
        if source and source not in self._source_titles():
            raise PersonaError(
                "مصدر غير مسجل: %s — سجّله بـsource أولًا" % source)
        if quote and (claim_type == "inference" or not source):
            raise PersonaError(
                "الاقتباس الحرفي من مصدر مسجل فقط، والاستنتاج "
                "لا يُقدَّم أبدًا كاقتباس")
        self.data["claims"].append(
            {"claim_type": claim_type, "text": text,
             "source": source, "quote": bool(quote),
             "at": float(now)})
        self._save()
        return self.show(now)

    def add_trait(self, layer, text, now, source=""):
        self._require()
        text = _text(text, "نص السمة")
        if layer not in TRAIT_LAYERS:
            raise PersonaError("الطبقة واحدة من %s: %r"
                               % ("/".join(TRAIT_LAYERS), layer))
        source = str(source or "").strip()
        if layer != "limit" and not source:
            raise PersonaError(
                "سمة %s بلا مصدر مرفوضة — السمات من مصادر علنية "
                "لا من انطباع" % layer)
        if source and source not in self._source_titles():
            raise PersonaError("مصدر غير مسجل: %s" % source)
        self.data["traits"].append(
            {"layer": layer, "text": text, "source": source,
             "at": float(now)})
        self._save()
        return self.show(now)

    # -- خطة اللقطات ---------------------------------------------
    def init_plan(self, title, total_seconds, character, wardrobe,
                  lighting, setting, now):
        self._require()
        if self.data["plan"] is not None:
            raise PersonaError("خطة قائمة أصلًا في هذا الملف")
        total = float(total_seconds)
        if not MIN_TOTAL <= total <= MAX_TOTAL:
            raise PersonaError(
                "مدة الفيديو %.0f–%.0f ثانية لخط القصص: %s"
                % (MIN_TOTAL, MAX_TOTAL, total))
        continuity = {
            "character": _text(character, "وصف الشخصية الثابت"),
            "wardrobe": _text(wardrobe, "الملابس الثابتة"),
            "lighting": _text(lighting, "الإضاءة الثابتة"),
            "setting": _text(setting, "المشهد الأساسي"),
        }
        blob = json.dumps(continuity, ensure_ascii=False,
                          sort_keys=True, allow_nan=False)
        self.data["plan"] = {
            "title": _text(title, "عنوان الفيديو"),
            "total_seconds": total, "continuity": continuity,
            "continuity_fingerprint": hashlib.sha256(
                blob.encode("utf-8")).hexdigest()[:12],
            "aspect": ASPECT, "caption_position": "bottom",
            "created_at": float(now),
        }
        self._save()
        return self.show(now)

    def add_shot(self, beat, seconds, action, camera, now,
                 caption=""):
        self._require()
        if self.data["plan"] is None:
            raise PersonaError("لا خطة بعد — plan قبل shot")
        seconds = float(seconds)
        if not MIN_SHOT <= seconds <= MAX_SHOT:
            raise PersonaError(
                "اللقطة %.0f–%.0f ثوانٍ (مقطع توليد واحد): %s"
                % (MIN_SHOT, MAX_SHOT, seconds))
        used = sum(s["seconds"] for s in self.data["shots"])
        total = self.data["plan"]["total_seconds"]
        if used + seconds > total:
            raise PersonaError(
                "تجاوز مدة الخطة: مستخدم %.1f + %.1f > %.1f ثانية"
                % (used, seconds, total))
        action = _text(action, "فعل اللقطة")
        for banned in ("نص أعلى", "كتابة أعلى", "text at top",
                       "title card"):
            if banned in action.lower():
                raise PersonaError(
                    "مرفوض: لا نص أعلى الشاشة ولا داخل الصورة — "
                    "الكتابة أسفل فقط في المونتاج")
        self.data["shots"].append({
            "index": len(self.data["shots"]) + 1,
            "beat": _text(beat, "نبضة اللقطة"),
            "seconds": seconds, "start": used,
            "action": action,
            "camera": _text(camera, "لغة الكاميرا"),
            "caption_bottom": str(caption or "").strip(),
            "at": float(now),
        })
        self._save()
        return self.show(now)

    def prompts(self):
        """برومبت سداسي لكل لقطة، الاستمرارية حرفية في الكل."""
        self._require()
        if self.data["plan"] is None:
            raise PersonaError("لا خطة بعد — plan قبل prompts")
        plan, cont = self.data["plan"], self.data["plan"]["continuity"]
        lock = ("same character in every shot: %s; wardrobe: %s; "
                "lighting: %s; setting: %s"
                % (cont["character"], cont["wardrobe"],
                   cont["lighting"], cont["setting"]))
        rows = []
        for shot in self.data["shots"]:
            prompt = (
                "[1 duration/aspect] %.0fs, %s. "
                "[2 character] %s. "
                "[3 setting] %s. "
                "[4 timed beat %.1f-%.1fs] %s: %s. "
                "[5 camera] %s. "
                "[6 audio] male Arabic narrator voice-over, "
                "no on-screen speech text. "
                "[restrictions] %s."
                % (shot["seconds"], ASPECT, lock, cont["setting"],
                   shot["start"], shot["start"] + shot["seconds"],
                   shot["beat"], shot["action"], shot["camera"],
                   RESTRICTIONS))
            rows.append({"index": shot["index"],
                         "seconds": shot["seconds"],
                         "prompt": prompt,
                         "caption_bottom": shot["caption_bottom"],
                         "continuity_fingerprint":
                             plan["continuity_fingerprint"]})
        return {"title": plan["title"], "prompts": rows,
                "planned_seconds": sum(s["seconds"]
                                       for s in self.data["shots"]),
                "total_seconds": plan["total_seconds"]}

    # -- فحص الفريمات --------------------------------------------
    def record_frame_check(self, shot_index, checks, now, drift=""):
        self._require()
        indexes = {s["index"] for s in self.data["shots"]}
        if int(shot_index) not in indexes:
            raise PersonaError("لقطة غير موجودة: %s" % shot_index)
        missing = [c for c in FRAME_CHECKS if c not in checks]
        if missing:
            raise PersonaError(
                "فحص فريم ناقص — بنود غير مقاسة: %s"
                % "، ".join(missing))
        verdict = {c: bool(checks[c]) for c in FRAME_CHECKS}
        passed = all(verdict.values())
        if not passed and not str(drift or "").strip():
            raise PersonaError(
                "لقطة فاشلة بلا ملاحظة انحراف مرفوضة — وثّق ما "
                "انحرف عن البرومبت قبل إعادة التوليد")
        self.data["frame_checks"][str(int(shot_index))] = {
            "checks": verdict, "passed": passed,
            "drift": str(drift or "").strip(), "at": float(now)}
        self._save()
        return self.show(now)

    # -- الحكم ---------------------------------------------------
    def show(self, now):
        self._require()
        persona = self.data["persona"]
        by_type = {t: sum(1 for c in self.data["claims"]
                          if c["claim_type"] == t)
                   for t in CLAIM_TYPES}
        layers = {layer: sum(1 for t in self.data["traits"]
                             if t["layer"] == layer)
                  for layer in TRAIT_LAYERS}
        persona_gaps = []
        if len(self.data["sources"]) < 2:
            persona_gaps.append("مصدران علنيان على الأقل")
        if by_type["fact"] < 1:
            persona_gaps.append("حقيقة موثقة واحدة على الأقل")
        if layers["limit"] < 1:
            persona_gaps.append("حد صدق واحد على الأقل (limit)")
        plan = self.data["plan"]
        planned = sum(s["seconds"] for s in self.data["shots"])
        unchecked, failed = [], []
        for shot in self.data["shots"]:
            check = self.data["frame_checks"].get(str(shot["index"]))
            if check is None:
                unchecked.append(shot["index"])
            elif not check["passed"]:
                failed.append({"index": shot["index"],
                               "drift": check["drift"],
                               "failed_checks": [
                                   c for c, ok
                                   in check["checks"].items()
                                   if not ok]})
        plan_gaps = []
        if plan is None:
            plan_gaps.append("لا خطة لقطات بعد")
        elif planned < plan["total_seconds"]:
            plan_gaps.append(
                "لقطات ناقصة: %.1f من %.1f ثانية"
                % (planned, plan["total_seconds"]))
        if unchecked:
            plan_gaps.append("لقطات بلا فحص فريم: %s" % unchecked)
        if failed:
            plan_gaps.append("لقطات فاشلة تحتاج إعادة توليد: %s"
                             % [f["index"] for f in failed])
        ready = not persona_gaps and not plan_gaps
        if ready:
            state, state_ar = "ready", "جاهز للنشر"
            next_ar = "انشر بالكتابة أسفل فقط وراجع أول تعليق"
        elif persona_gaps:
            state, state_ar = "persona_incomplete", "ملف ناقص"
            next_ar = "أكمل: %s" % "، ".join(persona_gaps)
        else:
            state, state_ar = "plan_incomplete", "خطة/فحص ناقص"
            next_ar = "أكمل: %s" % "، ".join(plan_gaps)
        return {
            "name": persona["name"], "purpose": persona["purpose"],
            "living": persona["living"], "state": state,
            "state_ar": state_ar, "next_ar": next_ar,
            "sources": len(self.data["sources"]),
            "claims_by_type": by_type, "traits_by_layer": layers,
            "persona_gaps": persona_gaps, "plan_gaps": plan_gaps,
            "planned_seconds": planned,
            "total_seconds": plan["total_seconds"] if plan else None,
            "shots": len(self.data["shots"]),
            "unchecked_shots": unchecked,
            "regenerate": failed,
            "continuity_fingerprint":
                plan["continuity_fingerprint"] if plan else None,
        }


def render_ar(result):
    """عرض عربي مختصر على نمط cmd_goal_loop في studio.py."""
    lines = ["الشخصية «%s» (%s): %s"
             % (result["name"], result["purpose"],
                result["state_ar"]),
             "  مصادر %d — حقائق %d/آراء %d/استنتاجات %d — "
             "حدود صدق %d"
             % (result["sources"],
                result["claims_by_type"]["fact"],
                result["claims_by_type"]["opinion"],
                result["claims_by_type"]["inference"],
                result["traits_by_layer"]["limit"])]
    if result["total_seconds"] is not None:
        lines.append("  لقطات %d (%.1f/%.1f ث) — استمرارية %s"
                     % (result["shots"], result["planned_seconds"],
                        result["total_seconds"],
                        result["continuity_fingerprint"]))
    if result["regenerate"]:
        lines.append("  إعادة توليد: %s"
                     % [r["index"] for r in result["regenerate"]])
    lines.append("التالي: %s" % result["next_ar"])
    return "\n".join(lines)
