#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عدّ أصوات المعضلة والكلمة المفتاحية من التعليقات — قراءة فقط.

المصدر: مسح ريل فيسبوك 2026-12-13 (دعوة «علّق بكلمة واحدة»
فجاءت أغلب التعليقات الكلمة نفسها بتهجئات متباينة: بمسافة
وبلا مسافة وبأخطاء حرف واحد). النمط المأخوذ: دعوة الرد
برمز واحد تجعل التعليقات قابلة للعدّ الآلي — بشرط تطبيع
متسامح مع التهجئة. التكييف مع خطنا: سؤال المعضلة المعتمد
«اكتب 1 أو 2» يولّد تعليقات رمز واحد أصلًا، لكن لا شيء في
الاستوديو كان يعدّها؛ فلا نعرف أي اختيار كسب ولا نستطيع
إعلان النتيجة في الفيديو التالي («أغلبكم اختار 2») بدليل.

هذه الوحدة تعدّ فقط: لا رد تلقائي، لا رسائل خاصة، لا قمع
تعليقات، ولا بوابة متابعة — الحوكمة القائمة (مراجعة بشرية)
كما هي. المدخل ملف تعليقات يملكه المشغّل (مخرجات قراءة
فيسبوك ``{data: [{text, ...}]}`` أو قائمة نصوص/قواميس أو
JSONL أو سطر لكل تعليق).

قواعد العدّ (حتمية، بلا شبكة):
- تطبيع: أرقام عربية مشرقية (١٢) وفارسية (۱۲) إلى لاتينية،
  حذف التشكيل والتطويل وعلامات الترقيم وإيموجي المفاتيح
  (1️⃣)، وتوحيد همزات الألف والياء/الألف المقصورة.
- مرادفات معلنة للخيارين الافتراضيين: 1 = واحد/الأول،
  2 = اتنين/اثنين/الثاني/التاني.
- الرقم داخل رقم أطول (12، 2026) ليس صوتًا.
- خياران في تعليق واحد، أو نفي قبل الرمز («مش 1») =
  ملتبس لا يُحسب لأي طرف.
- خيار كلمي (طوله ≥ 4): مطابقة بلا مسافات أولًا، ثم مسافة
  تحرير ≤ 1 (≤ 2 إن طال عن 8) بشرط أن تكون الأقرب وحيدة —
  تعادل الأقرب بين خيارين = ملتبس.
- تكرار المؤلف نفسه: أول صوت فقط افتراضيًا (إن عُرف المؤلف
  من author_id/author_name/author/from)؛ المكرر يُعدّ ويُعلن.
- عينة أقل من 10 أصوات محسوبة: تحذير صريح أن النسبة
  إرشادية لا حكم جمهور.

إعلان النتيجة في الفيديو التالي (2026-12-14): عدّ ذلك اليوم
وجد صوت جمهور واحدًا فقط على 6 فيديوهات، فلا يصح «أغلبكم
اختار 1». ``announcement_line`` يصوغ سطرًا صادقًا بحجم
العينة (صوت واحد/عينة صغيرة/تعادل/غالب بعينة كافية)،
و``queue_announcement`` يحفظه معلَّقًا في ملف حالة
(``runs/dilemma-announcement.json`` افتراضيًا) يقرأه الأمر
اليومي فيضعه في كابشن وأول تعليق الفيديو التالي،
و``consume_announcement`` يستهلكه مرة واحدة عند نجاح
النشر فقط — فلا يتكرر كل يوم ولا يضيع إن فشل النشر.
"""
import datetime
import json
import os
import re
import unicodedata

DEFAULT_OPTIONS = ("1", "2")
SMALL_SAMPLE = 10
_EXAMPLE_CAP = 5

# مرادفات الخيارين الافتراضيين بعد التطبيع (بلا همزات/تشكيل).
ALIASES = {
    "1": ("واحد", "الاول", "اول", "الاولي"),
    "2": ("اتنين", "اثنين", "اثنان", "الثاني", "التاني", "ثاني"),
}
_NEGATIONS = ("مش", "لا", "مو", "غير", "not", "no")
_DIGITS = str.maketrans(
    "٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_DIACRITICS = re.compile(r"[ً-ٰٟـ]")
# إيموجي مفتاح الرقم: رقم + محدد تنويع + علامة مربع (U+20E3).
_KEYCAP = re.compile(r"([0-9#*])️?⃣")
_TOKEN = re.compile(r"[0-9]+|[^\W\d_]+", re.UNICODE)


class DilemmaVotesError(ValueError):
    """خطأ مدخل عدّ الأصوات (رسالته عربية)."""


def normalize(text):
    """طبّع نص تعليق للمطابقة فقط — الأصل لا يتغير في العرض."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    text = _KEYCAP.sub(r"\1", text)
    text = text.translate(_DIGITS)
    text = _DIACRITICS.sub("", text)
    for src, dst in (("إ", "ا"), ("أ", "ا"), ("آ", "ا"),
                     ("ى", "ي"), ("ؤ", "و"), ("ئ", "ي")):
        text = text.replace(src, dst)
    return text.lower()


def _tokens(text):
    return _TOKEN.findall(normalize(text))


def _edit_distance(a, b, cap):
    """مسافة ليفنشتاين بسقف — ترجع cap+1 عند تجاوزه."""
    if abs(len(a) - len(b)) > cap:
        return cap + 1
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (ca != cb)))
        if min(cur) > cap:
            return cap + 1
        prev = cur
    return prev[-1]


def _option_forms(options):
    """{خيار: مجموعة صوره المطبعة} — الخيار ومرادفاته المعلنة."""
    forms = {}
    for opt in options:
        key = str(opt).strip()
        if not key:
            raise DilemmaVotesError("خيار فارغ في قائمة الخيارات")
        words = {normalize(key)}
        words.update(normalize(a) for a in ALIASES.get(key, ()))
        forms[key] = words
    if len(forms) < 2:
        raise DilemmaVotesError(
            "العدّ يحتاج خيارين مختلفين على الأقل")
    seen = {}
    for key, words in forms.items():
        for word in words:
            if word in seen and seen[word] != key:
                raise DilemmaVotesError(
                    "الصورة «%s» مشتركة بين خيارين — عدّ ملتبس "
                    "بالتصميم، غيّر الخيارات" % word)
            seen[word] = key
    return forms


def classify_comment(text, options=DEFAULT_OPTIONS):
    """صنّف تعليقًا: (الحالة، الخيار أو None، هل المطابقة ضبابية).

    الحالة: ``vote`` أو ``ambiguous`` أو ``none``.
    """
    forms = _option_forms(options)
    tokens = _tokens(text)
    if not tokens:
        return ("none", None, False)
    compact = "".join(tokens)
    hits = {}          # خيار -> ضبابي؟
    for idx, tok in enumerate(tokens):
        for key, words in forms.items():
            # المرادف الكلمي («أول»/«واحد») صوت في رد قصير
            # فقط — في جملة طويلة هو كلمة عادية لا اختيار.
            if tok in words and (tok == normalize(key)
                                 or len(tokens) <= 3):
                negated = idx > 0 and tokens[idx - 1] in _NEGATIONS
                if negated:
                    return ("ambiguous", None, False)
                hits.setdefault(key, False)
    if not hits:
        # كلمة بلا مسافات («freellm» عن «free llm») ثم الضبابي.
        for key, words in forms.items():
            for word in words:
                if len(word) >= 4 and compact == word.replace(
                        " ", ""):
                    hits[key] = False
    if not hits:
        best = {}
        for key, words in forms.items():
            for word in words:
                flat = word.replace(" ", "")
                if len(flat) < 4 or flat.isdigit():
                    continue
                cap = 2 if len(flat) > 8 else 1
                dist = _edit_distance(compact, flat, cap)
                if dist <= cap:
                    if key not in best or dist < best[key]:
                        best[key] = dist
        if best:
            nearest = min(best.values())
            winners = [k for k, d in best.items() if d == nearest]
            if len(winners) > 1:
                return ("ambiguous", None, True)
            hits[winners[0]] = True
    if len(hits) > 1:
        return ("ambiguous", None, any(hits.values()))
    if hits:
        key = next(iter(hits))
        return ("vote", key, hits[key])
    return ("none", None, False)


def _author_of(comment):
    if not isinstance(comment, dict):
        return None
    for field in ("author_id", "author_name", "author"):
        value = comment.get(field)
        if value:
            return str(value)
    sender = comment.get("from")
    if isinstance(sender, dict):
        value = sender.get("id") or sender.get("name")
        if value:
            return str(value)
    return None


def _text_of(comment):
    if isinstance(comment, str):
        return comment
    if isinstance(comment, (int, float)):
        return str(comment)
    if isinstance(comment, dict):
        for field in ("text", "message", "body", "comment"):
            if isinstance(comment.get(field), str):
                return comment[field]
    return ""


def tally(comments, options=DEFAULT_OPTIONS, dedupe_authors=True):
    """عدّ الأصوات في قائمة تعليقات — تقرير قاموسي حتمي."""
    options = tuple(str(o).strip() for o in options)
    _option_forms(options)  # تحقق مبكر برسالة عربية
    votes = {opt: 0 for opt in options}
    ambiguous, unrecognized = [], []
    fuzzy = duplicates = counted = 0
    seen_authors = set()
    total = 0
    for comment in comments or []:
        total += 1
        text = _text_of(comment)
        status, key, is_fuzzy = classify_comment(text, options)
        if status == "ambiguous":
            if len(ambiguous) < _EXAMPLE_CAP:
                ambiguous.append(text)
            continue
        if status == "none":
            if len(unrecognized) < _EXAMPLE_CAP:
                unrecognized.append(text)
            continue
        author = _author_of(comment) if dedupe_authors else None
        if author is not None:
            if author in seen_authors:
                duplicates += 1
                continue
            seen_authors.add(author)
        votes[key] += 1
        counted += 1
        fuzzy += 1 if is_fuzzy else 0
    shares = {opt: (round(100.0 * votes[opt] / counted, 1)
                    if counted else 0.0) for opt in options}
    ranked = sorted(options, key=lambda o: -votes[o])
    winner = None
    if counted and (len(ranked) == 1
                    or votes[ranked[0]] > votes[ranked[1]]):
        winner = ranked[0]
    margin = (votes[ranked[0]] - votes[ranked[1]]
              if counted and len(ranked) > 1 else 0)
    return {
        "options": list(options),
        "comments_seen": total,
        "counted": counted,
        "votes": votes,
        "shares_pct": shares,
        "winner": winner,
        "margin": margin,
        "fuzzy_matches": fuzzy,
        "duplicate_authors_skipped": duplicates,
        "ambiguous": ambiguous,
        "unrecognized_examples": unrecognized,
        "small_sample": counted < SMALL_SAMPLE,
        "verdict": _verdict(votes, shares, winner, counted),
    }


def _verdict(votes, shares, winner, counted):
    if not counted:
        return "لا أصوات محسوبة بعد — لا نتيجة تُعلن."
    if winner is None:
        return ("تعادل بين الخيارات في %d صوتًا محسوبًا — "
                "لا غالب يُعلن." % counted)
    return ("أغلبكم اختار %s: %d صوتًا (%.1f٪) من %d "
            "صوتًا محسوبًا." % (winner, votes[winner],
                                  shares[winner], counted))


def load_comments(path):
    """حمّل تعليقات من ملف: JSON/JSONL/نص سطر لكل تعليق."""
    path = os.path.expanduser(str(path))
    try:
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
    except OSError as exc:
        raise DilemmaVotesError(
            "تعذر قراءة ملف التعليقات %s: %s" % (path, exc))
    raw = raw.strip()
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if data is not None:
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            for field in ("data", "comments", "items"):
                if isinstance(data.get(field), list):
                    return data[field]
        raise DilemmaVotesError(
            "ملف التعليقات JSON بلا قائمة تعليقات "
            "(قائمة أو {data: [...]})")
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    parsed = []
    for line in lines:
        try:
            parsed.append(json.loads(line))
        except ValueError:
            parsed.append(line)
    return parsed


def format_report(result):
    """تقرير عربي مقروء من نتيجة ``tally``."""
    lines = ["أصوات المعضلة من %d تعليقًا (%d صوتًا محسوبًا):"
             % (result["comments_seen"], result["counted"])]
    for opt in result["options"]:
        lines.append("  %s: %d صوتًا (%.1f٪)"
                     % (opt, result["votes"][opt],
                        result["shares_pct"][opt]))
    lines.append(result["verdict"])
    if result["fuzzy_matches"]:
        lines.append("مطابقات بتهجئة متقاربة حُسبت: %d"
                     % result["fuzzy_matches"])
    if result["duplicate_authors_skipped"]:
        lines.append("أصوات مكررة من مؤلف نفسه تُخطيت: %d"
                     % result["duplicate_authors_skipped"])
    if result["ambiguous"]:
        lines.append("ملتبسة لم تُحسب (أمثلة): %s"
                     % " | ".join(result["ambiguous"]))
    if result["small_sample"] and result["counted"]:
        lines.append("تنبيه: عينة صغيرة (أقل من %d أصوات) — "
                     "النسبة إرشادية لا حكم جمهور."
                     % SMALL_SAMPLE)
    return "\n".join(lines)


# ─── إعلان نتيجة المعضلة في الفيديو التالي (مرة واحدة) ───
ANNOUNCEMENT_FILENAME = "dilemma-announcement.json"


def announcement_line(result, question="", labels=None):
    """سطر إعلان نتيجة صادق بحجم العينة — أو None إن لا صوت.

    result: مخرجات ``tally``. labels: {خيار: اسم مقروء}
    مثل {"1": "الصبر", "2": "العفة"}. «أغلبكم اختار» لا
    تُقال إلا بعينة ≥ SMALL_SAMPLE وغالب فعلي؛ دونها يُعلن
    العدد الحقيقي وتُدعى الأصوات لمعضلة اليوم — لا فائز
    مخترع من صوت واحد."""
    counted = int((result or {}).get("counted") or 0)
    if counted <= 0:
        return None
    votes = (result or {}).get("votes") or {}
    winner = (result or {}).get("winner")
    labels = labels or {}

    def named(opt):
        label = str(labels.get(opt) or "").strip()
        return "«%s» %s" % (opt, label) if label else "«%s»" % opt

    prefix = ("سألناكم: %s " % question.strip()
              if (question or "").strip() else "")
    invite = "اكتب 1 أو 2 في تعليق"
    if counted == 1 and winner is not None:
        return ("%sوصلنا صوت واحد بس اختار %s… لسه مستنيين "
                "صوتك في معضلة النهارده: %s، والنتيجة هنعلنها "
                "أول ما الأصوات تكمل."
                % (prefix, named(winner), invite))
    if winner is None:
        if counted < SMALL_SAMPLE:
            return ("%sوصلنا %d أصوات بس ومتعادلين لحد "
                    "دلوقتي… صوتك هو اللي هيحسم: %s في معضلة "
                    "النهارده، والنتيجة هنعلنها أول ما الأصوات "
                    "تكمل." % (prefix, counted, invite))
        return ("%sتعادلتم بـ%d صوت ولسه مفيش غالب… ومعضلة "
                "النهارده مستنية صوتك: %s 👇"
                % (prefix, counted, invite))
    if counted < SMALL_SAMPLE:
        return ("%sوصلنا %d أصوات بس، والأكتر لحد دلوقتي %s "
                "(%d من %d)… عينة صغيرة لسه وصوتك يفرق: %s "
                "في معضلة النهارده، والنتيجة هنعلنها أول ما "
                "الأصوات تكمل."
                % (prefix, counted, named(winner),
                   int(votes.get(winner) or 0), counted, invite))
    return ("%sأغلبكم اختار %s: %d من %d صوت… ومعضلة "
            "النهارده مستنية صوتك: %s 👇"
            % (prefix, named(winner),
               int(votes.get(winner) or 0), counted, invite))


def _now_iso(now=None):
    if now:
        return str(now)
    return datetime.datetime.now().astimezone().isoformat(
        timespec="seconds")


def _write_state(path, record):
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(record, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    os.replace(tmp, path)


def peek_announcement(path):
    """اقرأ سجل الإعلان المعلَّق بلا استهلاك — أو None.

    غياب الملف أو سجل مستهلَك = None. ملف تالف يرفع
    DilemmaVotesError برسالة عربية (المستدعي يقرر: الأمر
    اليومي يحذّر ويمضي بلا إعلان بدل كسر النشر)."""
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            record = json.load(fh)
    except (OSError, ValueError) as exc:
        raise DilemmaVotesError(
            "ملف إعلان نتيجة المعضلة تالف (%s): %s" % (path, exc))
    if not isinstance(record, dict) \
            or record.get("status") != "pending" \
            or not str(record.get("line") or "").strip():
        return None
    return dict(record, line=str(record["line"]).strip(),
                path=os.path.abspath(path))


def queue_announcement(path, line, source="", now=None):
    """علّق سطر إعلان نتيجة للفيديو اليومي التالي.

    يرفض الكتابة فوق إعلان معلَّق لم يُعلن بعد (لا تضيع
    نتيجة بصمت)؛ بعد الاستهلاك يصح تعليق إعلان جديد.
    يرجع السجل المحفوظ."""
    line = str(line or "").strip()
    if not line:
        raise DilemmaVotesError("سطر إعلان النتيجة فارغ")
    if peek_announcement(path) is not None:
        raise DilemmaVotesError(
            "يوجد إعلان نتيجة معلَّق لم يُنشر بعد في %s — "
            "انشره أو احذف الملف يدويًا قبل تعليق إعلان جديد"
            % path)
    record = {"line": line, "status": "pending",
              "source": str(source or ""),
              "queued_at": _now_iso(now),
              "consumed_at": None, "consumed_for": None}
    _write_state(path, record)
    return dict(record, path=os.path.abspath(path))


def consume_announcement(path, consumed_for="", now=None):
    """استهلك الإعلان المعلَّق مرة واحدة — يرجع السجل أو None.

    يُستدعى عند نجاح نشر الفيديو الذي حمل السطر فقط؛
    استدعاء ثانٍ (أو بلا معلَّق) يرجع None فلا يتكرر
    الإعلان في فيديو لاحق."""
    record = peek_announcement(path)
    if record is None:
        return None
    record.pop("path", None)
    record.update(status="consumed",
                  consumed_at=_now_iso(now),
                  consumed_for=str(consumed_for or ""))
    _write_state(path, record)
    return dict(record, path=os.path.abspath(path))
