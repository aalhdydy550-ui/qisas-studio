#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّة بحث لقصص عربية — أنماط Parallel Search وGrok X من الصفر.

المصدرا نمط فقط (مسح عام 2026-12-14، بلا تثبيت/تسجيل/مفاتيح/
نسخ كود): Parallel Search MCP ‏(parallel-web/search-mcp) ومهارة
Grok X Search ‏(kgmkm/muse-grok-x-search).

ما أُخذ كنمط وأُعيد بناؤه محليًا بلا أي شبكة:
- هدف بحث واحد + أسئلة فرعية مستقلة تُبحث بالتوازي في موجات
  محدودة، ولكل سؤال استعلامات قصيرة (2–3 تكفي عادة) بدل سؤال
  واحد طويل — وحدود صريحة: استعلامات/مصادر/جلب صفحات/توازٍ.
- فصل «بحث» عن «جلب صفحة محددة»: الخطة تعدّ الجلب منفصلًا
  بسقفه، والمقتطفات العائدة نص طرف ثالث غير موثوق حتى تُتحقق.
- سجل مصادر واقتباسات: كل ادعاء في القصة مربوط بمصدر ورابط
  واقتباس حرفي؛ التحقق محسوب (تطابق الاقتباس مع مقتطف المصدر،
  تنوّع النطاقات، تعارض صريح) لا مروي — ادعاء بلا مصدر لا يمر.
- بحث اجتماعي قراءة فقط بالتصميم: خطة بنطاق ضيق (منصات/حسابات/
  مدى تاريخي/سقف نتائج وتكرار) وقائمة أفعال كتابة ممنوعة
  (نشر/رد/إعجاب/إعادة نشر/متابعة) — والخطة لا تُنفَّذ هنا أبدًا:
  تُعلن الحاجة لمفتاح/اشتراك (مثل اشتراك Grok/X Premium أو
  مفتاح API) أو موصّل رسمي، وتتوقف عند الإعلان (بوابة المبلغ).
- خصوصية قبل الإرسال: الاستعلامات تغادر الجهاز لأي مزوّد بحث،
  فتُفحص الخطة عن بريد/هاتف/أسرار ظاهرة وتُحجب من الخطة.

ما رُفض: تثبيت أي خادم MCP أو مهارة، أي حساب/مفتاح/اشتراك،
الكشط وتجاوز حدود المنصات، واعتبار ملخص نموذج مصدرًا بلا رابط
أصلي يُراجَع.
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from urllib.parse import urlparse

MAX_SUBQUESTIONS = 12
MAX_QUERIES_PER_QUESTION = 5
MAX_SOURCES_CAP = 200
MAX_PARALLEL_CAP = 6
SOCIAL_MAX_RESULTS_CAP = 50
SOCIAL_MAX_PER_DAY_CAP = 10

# منصات اجتماعية: ما يلزم لبحثها قراءةً فقط — إعلان لا تنفيذ.
SOCIAL_PLATFORMS = {
    "x": {"label": "X (تويتر سابقًا)",
          "requires": "اشتراك Grok/X Premium أو مفتاح xAI API — "
                      "لا بحث مجاني رسمي بلا حساب"},
    "facebook": {"label": "فيسبوك",
                 "requires": "موصّل فيسبوك الرسمي المتصل بالحساب "
                             "(قراءة فقط)"},
    "instagram": {"label": "إنستغرام",
                  "requires": "موصّل إنستغرام الرسمي المتصل "
                              "(قراءة فقط)"},
    "threads": {"label": "ثريدز",
                "requires": "موصّل ثريدز الرسمي المتصل "
                            "(قراءة فقط)"},
    "youtube": {"label": "يوتيوب",
                "requires": "مفتاح YouTube Data API الرسمي"},
}
WRITE_ACTIONS = ("post", "reply", "like", "repost", "follow",
                 "comment", "share", "dm", "delete")
WRITE_ACTIONS_AR = ("نشر", "رد", "إعجاب", "إعادة نشر", "متابعة",
                    "تعليق", "مشاركة", "رسالة خاصة", "حذف")

_SECRET_RE = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.]+|(?:\+?\d[\s-]?){10,}\d|"
    r"(?:api[_-]?key|token|password|secret|كلمة\s*السر)\s*[:=]\s*\S+",
    re.IGNORECASE)
_TOKEN_PARAM_RE = re.compile(
    r"[?&](?:token|api[_-]?key|access_token|password|secret)=",
    re.IGNORECASE)


class ResearchError(ValueError):
    pass


def _clean(text, what):
    value = str(text or "").strip()
    if not value:
        raise ResearchError("%s مطلوب" % what)
    return value


def _check_private(text, what):
    """استعلام يغادر الجهاز: لا بريد/هاتف/سرّ ظاهر فيه."""
    if _SECRET_RE.search(str(text)):
        raise ResearchError(
            "%s يحوي بريدًا/هاتفًا/سرًّا ظاهرًا — الاستعلامات "
            "تُرسل لمزوّد بحث خارجي، احذفه أولًا" % what)


def normalize_ar(text):
    """تطبيع للمطابقة: تشكيل وتطويل وألفات وياء/تاء مربوطة."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = re.sub(r"[ً-ٰٟـ]", "", text)
    for src, dst in (("أإآٱ", "ا"), ("ى", "ي"), ("ة", "ه"),
                     ("ؤ", "و"), ("ئ", "ي")):
        for ch in src:
            text = text.replace(ch, dst)
    return re.sub(r"\s+", " ", text).strip().lower()


def parse_subquestion(text):
    """«السؤال|استعلام قصير;استعلام آخر» → dict سؤال فرعي."""
    raw = _clean(text, "السؤال الفرعي")
    if "|" in raw:
        question, _, queries = raw.partition("|")
        query_list = [q.strip() for q in queries.split(";")
                      if q.strip()]
    else:
        question, query_list = raw, [raw]
    question = _clean(question, "نص السؤال الفرعي")
    if not query_list:
        raise ResearchError("سؤال فرعي بلا استعلام: %r" % text)
    if len(query_list) > MAX_QUERIES_PER_QUESTION:
        raise ResearchError(
            "استعلامات السؤال الواحد ≤%d (2–3 تكفي عادة): %r"
            % (MAX_QUERIES_PER_QUESTION, question))
    _check_private(question, "السؤال الفرعي")
    for query in query_list:
        _check_private(query, "الاستعلام")
    return {"question": question, "queries": query_list}


def plan_waves(subquestions, max_parallel):
    """موجات متوازية: أسئلة مستقلة تُبحث معًا بسقف توازٍ."""
    return [subquestions[i:i + max_parallel]
            for i in range(0, len(subquestions), max_parallel)]


def _domain(url):
    host = urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host


def _check_url(url):
    url = _clean(url, "رابط المصدر")
    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ResearchError("رابط مصدر http(s) كامل مطلوب: %r" % url)
    if parsed.username or parsed.password \
            or _TOKEN_PARAM_RE.search(url):
        raise ResearchError(
            "رابط يحمل بيانات دخول/توكن مرفوض في السجل: %r"
            % _domain(url))
    return url


class ResearchKit:
    """خطة بحث + سجل مصادر وادعاءات في ملف JSON محلي واحد."""

    def __init__(self, path):
        self.path = os.path.expanduser(path)
        self.data = None
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as fh:
                loaded = json.load(fh)
            if not isinstance(loaded, dict) \
                    or "objective" not in loaded:
                raise ResearchError("ملف بحث تالف: %s" % self.path)
            self.data = loaded

    def _require(self):
        if self.data is None:
            raise ResearchError("لا خطة بحث بعد — ابدأ بـinit")

    def _save(self):
        parent = os.path.dirname(os.path.abspath(self.path))
        os.makedirs(parent, exist_ok=True)
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self.data, fh, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(tmp, self.path)

    # -- خطة البحث المتوازية ------------------------------------
    def init(self, objective, subquestions, now,
             max_parallel=3, max_sources=30, max_fetches=10):
        if self.data is not None:
            raise ResearchError(
                "خطة قائمة أصلًا في هذا الملف — ملف جديد لبحث جديد")
        objective = _clean(objective, "هدف البحث")
        _check_private(objective, "هدف البحث")
        parsed = [parse_subquestion(q) if isinstance(q, str) else q
                  for q in (subquestions or [])]
        if not parsed:
            raise ResearchError("سؤال فرعي واحد على الأقل")
        if len(parsed) > MAX_SUBQUESTIONS:
            raise ResearchError("الأسئلة الفرعية ≤%d — ضيّق الهدف"
                                % MAX_SUBQUESTIONS)
        questions = [q["question"] for q in parsed]
        if len(set(questions)) != len(questions):
            raise ResearchError("أسئلة فرعية مكررة")
        for name, value, cap in (
                ("التوازي", max_parallel, MAX_PARALLEL_CAP),
                ("المصادر", max_sources, MAX_SOURCES_CAP),
                ("جلب الصفحات", max_fetches, MAX_SOURCES_CAP)):
            if not 1 <= int(value) <= cap:
                raise ResearchError("سقف %s بين 1 و%d" % (name, cap))
        self.data = {
            "objective": objective, "subquestions": parsed,
            "limits": {"max_parallel": int(max_parallel),
                       "max_sources": int(max_sources),
                       "max_fetches": int(max_fetches),
                       "max_queries": sum(len(q["queries"])
                                          for q in parsed)},
            "sources": [], "claims": [], "fetches_used": 0,
            "created_at": float(now),
        }
        self._save()
        return self.plan()

    def plan(self):
        self._require()
        waves = plan_waves(self.data["subquestions"],
                           self.data["limits"]["max_parallel"])
        return {
            "objective": self.data["objective"],
            "waves": [[q["question"] for q in wave]
                      for wave in waves],
            "subquestions": self.data["subquestions"],
            "limits": self.data["limits"],
            "provider_needs_ar":
                "تنفيذ البحث خارج هذه الوحدة: مزوّد بحث ويب "
                "(مجاني محدود المعدل أو حساب لحدود أعلى) — "
                "الاستعلامات تغادر الجهاز إليه، والمقتطفات "
                "العائدة غير موثوقة حتى تُسجَّل وتُتحقق هنا",
            "next_ar": "ابحث موجة موجة، وسجّل كل مصدر بـadd-source "
                       "قبل أي ادعاء في القصة",
        }

    # -- سجل المصادر ---------------------------------------------
    def add_source(self, url, title, now, publisher="",
                   published="", excerpt="", question=""):
        self._require()
        url = _check_url(url)
        title = _clean(title, "عنوان المصدر")
        if len(self.data["sources"]) \
                >= self.data["limits"]["max_sources"]:
            raise ResearchError(
                "بلغت سقف المصادر (%d) — راجع الخطة قبل الزيادة"
                % self.data["limits"]["max_sources"])
        known = {normalize_ar(s["url"].rstrip("/"))
                 for s in self.data["sources"]}
        if normalize_ar(url.rstrip("/")) in known:
            raise ResearchError("مصدر مكرر بالرابط نفسه: %s"
                                % _domain(url))
        if question and question not in [
                q["question"] for q in self.data["subquestions"]]:
            raise ResearchError("سؤال فرعي مجهول: %r" % question)
        source = {
            "id": "s%d" % (len(self.data["sources"]) + 1),
            "url": url, "domain": _domain(url), "title": title,
            "publisher": str(publisher), "published": str(published),
            "excerpt": str(excerpt), "question": str(question),
            "accessed_at": float(now),
        }
        self.data["sources"].append(source)
        self._save()
        return source

    def record_fetch(self, url):
        """عدّ جلب صفحة محددة ضد سقفه — بلا جلب فعلي هنا."""
        self._require()
        _check_url(url)
        if self.data["fetches_used"] \
                >= self.data["limits"]["max_fetches"]:
            raise ResearchError(
                "بلغت سقف جلب الصفحات (%d) — المقتطفات تكفي أو "
                "راجع الخطة" % self.data["limits"]["max_fetches"])
        self.data["fetches_used"] += 1
        self._save()
        return {"fetches_used": self.data["fetches_used"],
                "fetches_left": self.data["limits"]["max_fetches"]
                - self.data["fetches_used"]}

    # -- الادعاءات والتحقق ---------------------------------------
    def add_claim(self, text, citations):
        """ادعاء + اقتباسات [(source_id, quote, stance)].

        stance: supports (يدعم) أو contradicts (يناقض).
        """
        self._require()
        text = _clean(text, "نص الادعاء")
        by_id = {s["id"]: s for s in self.data["sources"]}
        parsed = []
        for cite in citations or []:
            if isinstance(cite, str):  # «s1:اقتباس» أو «s1:!اقتباس»
                sid, _, quote = cite.partition(":")
                stance = "supports"
                if quote.startswith("!"):
                    stance, quote = "contradicts", quote[1:]
                cite = {"source": sid.strip(),
                        "quote": quote.strip(), "stance": stance}
            sid = cite.get("source", "")
            if sid not in by_id:
                raise ResearchError("مصدر مجهول في الاقتباس: %r"
                                    % sid)
            quote = _clean(cite.get("quote"), "نص الاقتباس")
            stance = cite.get("stance", "supports")
            if stance not in ("supports", "contradicts"):
                raise ResearchError("موقف الاقتباس supports أو "
                                    "contradicts: %r" % stance)
            parsed.append({"source": sid, "quote": quote,
                           "stance": stance})
        if not parsed:
            raise ResearchError(
                "ادعاء بلا اقتباس مصدر مرفوض — سجّل المصدر أولًا")
        claim = {"id": "c%d" % (len(self.data["claims"]) + 1),
                 "text": text, "citations": parsed}
        self.data["claims"].append(claim)
        self._save()
        return claim

    def _claim_verdict(self, claim):
        by_id = {s["id"]: s for s in self.data["sources"]}
        support_domains, contradicted, mismatched = set(), False, []
        for cite in claim["citations"]:
            source = by_id[cite["source"]]
            excerpt = normalize_ar(source["excerpt"])
            matched = bool(excerpt) and \
                normalize_ar(cite["quote"]) in excerpt
            if not matched:
                mismatched.append(cite["source"])
            elif cite["stance"] == "contradicts":
                contradicted = True
            else:
                support_domains.add(source["domain"])
        if mismatched:
            state, state_ar = "quote_mismatch", \
                "اقتباس لا يطابق مقتطف مصدره (%s)" \
                % "، ".join(mismatched)
        elif contradicted:
            state, state_ar = "contested", "متنازع: مصدر يناقضه"
        elif len(support_domains) >= 2:
            state, state_ar = "verified", \
                "مؤكد من %d نطاقات مستقلة" % len(support_domains)
        elif len(support_domains) == 1:
            state, state_ar = "single_source", "مصدر واحد فقط"
        else:
            state, state_ar = "unsupported", "بلا دعم مطابق"
        return {"id": claim["id"], "text": claim["text"],
                "state": state, "state_ar": state_ar,
                "support_domains": sorted(support_domains)}

    def verify(self):
        self._require()
        rows = [self._claim_verdict(c) for c in self.data["claims"]]
        blockers = [r for r in rows
                    if r["state"] in ("quote_mismatch", "contested",
                                      "unsupported")]
        singles = [r for r in rows if r["state"] == "single_source"]
        answered = {s["question"] for s in self.data["sources"]
                    if s["question"]}
        unanswered = [q["question"]
                      for q in self.data["subquestions"]
                      if q["question"] not in answered]
        ready = bool(rows) and not blockers and not unanswered
        if not rows:
            next_ar = "لا ادعاءات بعد — سجّل مصادر ثم ادعاءاتها"
        elif blockers:
            next_ar = "أصلح الادعاءات المحجوبة قبل كتابة القصة: %s" \
                % "، ".join(r["id"] for r in blockers)
        elif unanswered:
            next_ar = "أسئلة بلا مصدر مسجل: %s" \
                % "؛ ".join(unanswered)
        elif singles:
            next_ar = "جاهز بحذر: %d ادعاء بمصدر واحد — مصدر " \
                      "ثانٍ من نطاق آخر يقوّيه" % len(singles)
        else:
            next_ar = "كل الادعاءات مؤكدة — اكتب القصة بالاقتباسات"
        return {
            "objective": self.data["objective"], "claims": rows,
            "sources": len(self.data["sources"]),
            "unanswered_questions": unanswered,
            "ready_for_story": ready, "next_ar": next_ar,
        }

    def show(self):
        self._require()
        result = self.plan()
        result.update({"sources": self.data["sources"],
                       "claims": self.data["claims"],
                       "fetches_used": self.data["fetches_used"],
                       "verify": self.verify()})
        return result


def social_plan(platform, query, handles=None, since="",
                until="", max_results=10, per_day=2):
    """خطة بحث اجتماعي قراءة فقط — تُعلن الحاجة ولا تُنفِّذ.

    لا كشط ولا تجاوز ولا اشتراك مدفوع من هنا: الناتج خطة بنطاق
    ضيق وأفعال كتابة ممنوعة ومتطلب وصول صريح، والتنفيذ — إن
    وافق المستخدم على المبلغ/الاشتراك — بأداة رسمية خارج الوحدة،
    ونتائجها ملخصات تُراجَع من روابط المنشورات الأصلية.
    """
    platform = str(platform or "").strip().lower()
    if platform not in SOCIAL_PLATFORMS:
        raise ResearchError(
            "منصة غير مدعومة: %r — المدعوم: %s"
            % (platform, "، ".join(sorted(SOCIAL_PLATFORMS))))
    query = _clean(query, "استعلام البحث الاجتماعي")
    _check_private(query, "الاستعلام الاجتماعي")
    for action in WRITE_ACTIONS + WRITE_ACTIONS_AR:
        if re.search(r"(?:^|\s)%s(?:\s|$)" % re.escape(action),
                     query.lower()):
            raise ResearchError(
                "الاستعلام يطلب فعل كتابة (%s) — البحث قراءة "
                "فقط بالتصميم" % action)
    clean_handles = []
    for handle in handles or []:
        handle = str(handle).strip().lstrip("@")
        if not re.fullmatch(r"[\w.\-]{1,30}", handle):
            raise ResearchError("حساب غير صالح: %r" % handle)
        clean_handles.append("@" + handle)
    if since and until and str(since) > str(until):
        raise ResearchError("المدى التاريخي مقلوب: %s بعد %s"
                            % (since, until))
    if not 1 <= int(max_results) <= SOCIAL_MAX_RESULTS_CAP:
        raise ResearchError("سقف النتائج بين 1 و%d — نطاق ضيق"
                            % SOCIAL_MAX_RESULTS_CAP)
    if not 1 <= int(per_day) <= SOCIAL_MAX_PER_DAY_CAP:
        raise ResearchError("تكرار البحث اليومي ≤%d — تردد منخفض"
                            % SOCIAL_MAX_PER_DAY_CAP)
    spec = SOCIAL_PLATFORMS[platform]
    return {
        "platform": platform, "platform_ar": spec["label"],
        "query": query, "handles": clean_handles,
        "since": str(since), "until": str(until),
        "max_results": int(max_results), "per_day": int(per_day),
        "read_only": True, "executed": False,
        "forbidden_actions": list(WRITE_ACTIONS),
        "requires_ar": spec["requires"],
        "status": "blocked_pending_access",
        "next_ar": "لم يُنفَّذ شيء: يلزم %s. بموافقة صريحة على "
                   "المبلغ/الاشتراك يُنفَّذ بأداة رسمية، وكل نتيجة "
                   "تُسجَّل برابط منشورها الأصلي وتاريخه وحسابه "
                   "قبل اعتمادها مصدرًا" % spec["requires"],
    }


def dispatch(args):
    """تنفيذ أمر research-kit واحد → dict نتيجة (للوصل بـstudio)."""
    import time
    now = float(args.now) if getattr(args, "now", "") else time.time()
    if args.action == "social-plan":
        return social_plan(
            args.platform, args.query,
            handles=[h for h in (args.handles or "").split(",")
                     if h.strip()],
            since=args.since, until=args.until,
            max_results=args.max_results, per_day=args.per_day)
    kit = ResearchKit(args.file)
    if args.action == "init":
        return kit.init(args.objective, args.subquestion or [], now,
                        max_parallel=args.max_parallel,
                        max_sources=args.max_sources,
                        max_fetches=args.max_fetches)
    if args.action == "plan":
        return kit.plan()
    if args.action == "add-source":
        return kit.add_source(
            args.url, args.title, now, publisher=args.publisher,
            published=args.published, excerpt=args.excerpt,
            question=args.question)
    if args.action == "fetch":
        return kit.record_fetch(args.url)
    if args.action == "add-claim":
        return kit.add_claim(args.claim, args.cite or [])
    if args.action == "show":
        return kit.show()
    return kit.verify()


def register(subparsers):
    """تسجيل أمر research-kit في مُحلِّل studio (بلا لمسه هنا)."""
    p = subparsers.add_parser(
        "research-kit",
        help="عدّة بحث قصص: init خطة متوازية بهدف وأسئلة فرعية "
             "وحدود، add-source/add-claim سجل مصادر واقتباسات، "
             "verify تحقق ادعاءات محسوب، social-plan خطة بحث "
             "اجتماعي قراءة فقط تعلن حاجة مفتاح/اشتراك ولا تنفّذ")
    p.add_argument("action", choices=[
        "init", "plan", "add-source", "fetch", "add-claim",
        "verify", "show", "social-plan"])
    p.add_argument("--file", default="runs/research-kit.json")
    p.add_argument("--objective", default="",
                   help="هدف البحث (init)")
    p.add_argument("--subquestion", action="append", default=[],
                   help="«سؤال|استعلام;استعلام» — يكرر (init)")
    p.add_argument("--max-parallel", type=int, default=3)
    p.add_argument("--max-sources", type=int, default=30)
    p.add_argument("--max-fetches", type=int, default=10)
    p.add_argument("--url", default="",
                   help="رابط المصدر/الصفحة (add-source/fetch)")
    p.add_argument("--title", default="", help="عنوان المصدر")
    p.add_argument("--publisher", default="")
    p.add_argument("--published", default="",
                   help="تاريخ نشر المصدر كما يظهر فيه")
    p.add_argument("--excerpt", default="",
                   help="مقتطف المصدر الذي تُطابَق عليه الاقتباسات")
    p.add_argument("--question", default="",
                   help="السؤال الفرعي الذي يجيب عنه المصدر")
    p.add_argument("--claim", default="", help="نص الادعاء")
    p.add_argument("--cite", action="append", default=[],
                   help="اقتباس «s1:نص» أو مناقض «s1:!نص» — يكرر")
    p.add_argument("--platform", default="x",
                   choices=sorted(SOCIAL_PLATFORMS))
    p.add_argument("--query", default="",
                   help="استعلام البحث الاجتماعي (social-plan)")
    p.add_argument("--handles", default="",
                   help="حسابات مفصولة بفواصل (social-plan)")
    p.add_argument("--since", default="", help="من تاريخ ISO")
    p.add_argument("--until", default="", help="إلى تاريخ ISO")
    p.add_argument("--max-results", type=int, default=10)
    p.add_argument("--per-day", type=int, default=2)
    p.add_argument("--now", default="",
                   help="وقت مُحقن epoch (افتراضي الآن)")
    p.add_argument("--json", action="store_true",
                   help="اطبع النتيجة JSON")
    return p


def _human(result):
    if "waves" in result and "claims" not in result:
        lines = ["هدف البحث: %s" % result["objective"]]
        for i, wave in enumerate(result["waves"], 1):
            lines.append("  موجة %d (بالتوازي): %s"
                         % (i, "؛ ".join(wave)))
        lines.append("الحدود: %s" % result["limits"])
        lines.append(result["provider_needs_ar"])
        lines.append("التالي: %s" % result["next_ar"])
        return "\n".join(lines)
    if result.get("read_only"):
        return ("خطة بحث اجتماعي قراءة فقط — %s: «%s»\n%s"
                % (result["platform_ar"], result["query"],
                   result["next_ar"]))
    if "ready_for_story" in result:
        lines = ["التحقق: %s" % result["objective"]]
        for row in result["claims"]:
            lines.append("  %s %s — %s"
                         % (row["id"], row["text"], row["state_ar"]))
        lines.append("جاهز للقصة: %s — التالي: %s"
                     % ("نعم" if result["ready_for_story"] else "لا",
                        result["next_ar"]))
        return "\n".join(lines)
    return json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False)


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="research-kit",
        description="عدّة بحث قصص عربية: خطة متوازية وسجل مصادر "
                    "وتحقق ادعاءات وخطة اجتماعية قراءة فقط")
    register(ap.add_subparsers(dest="command"))
    args = ap.parse_args(argv)
    if not getattr(args, "action", None):
        ap.print_help()
        return 2
    try:
        result = dispatch(args)
    except (ResearchError, OSError) as exc:
        print("خطأ: %s" % exc, file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=1, allow_nan=False)
          if args.json else _human(result))
    if "ready_for_story" in result:
        return 0 if result["ready_for_story"] else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
