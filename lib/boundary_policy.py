# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""سياسة حدود بسياق كامل ومحاكاة «ماذا لو» (مسح CopilotKit/OpenBot).

أنماط معاد بناؤها من الصفر، لا كود منقول:
- قواعد forbid تُقيَّم قبل permit، وغياب السياسة لا يسمح بشيء،
  وقاعدة لا تُقيَّم ترفض بدل أن تفتح (fail closed).
- القاعدة تنظر في سياق الفعل كله: الأداة، النية، المضيف، الأمر،
  الملف، البوت، ومن بدأ التشغيل (initiator) — فيمكن رفض روتين
  مجدول ما يُسمح به لإنسان.
- كل رفض يحمل القاعدة التي سبّبته (سجل تدقيق قابل للقراءة).
- محاكاة what-if: جرّب قواعد مرشحة على حالات قبل اعتمادها.
- أداة مجهولة تُصنَّف كتابة (الأشد)، لا قراءة.
- تسجيل نقطة نهاية وكيل: العناوين الخاصة مرفوضة إلا بقائمة سماح
  دقيقة (مضيف أو مضيف:منفذ، بلا wildcards وبلا URL)، وعناوين
  بيانات اعتماد السحابة مرفوضة دائمًا مهما كانت القائمة.
"""
import fnmatch
import json
import os
from urllib.parse import urlparse

from lib import strict as _strict

CONTEXT_FIELDS = ("tool", "intent", "host", "command", "file",
                  "bot", "actor", "initiator")
EFFECTS = ("forbid", "permit")

# أدوات معروفة القراءة؛ ما عداها كتابة حتى يثبت العكس.
KNOWN_READS = frozenset({
    "read", "list", "search", "fetch", "get", "show", "status",
    "check", "inspect", "view", "describe",
})

# عناوين بيانات اعتماد السحابة — مرفوضة دائمًا.
METADATA_HOSTS = frozenset({
    "169.254.169.254", "metadata.google.internal",
    "100.100.100.200", "fd00:ec2::254",
})


class BoundaryError(ValueError):
    pass


def classify_tool(tool, known_reads=None, known_writes=None):
    """تصنيف أداة: قراءة معروفة فقط قراءة؛ المجهولة كتابة."""
    name = str(tool or "").strip().lower()
    if not name:
        raise BoundaryError("اسم الأداة فارغ")
    reads = KNOWN_READS if known_reads is None else {
        str(r).lower() for r in known_reads}
    writes = {str(w).lower() for w in (known_writes or ())}
    if name in writes:
        return "write"
    if name in reads:
        return "read"
    # آخر مقطع بعد / أو . يحدد الفعل إن كان معروفًا
    tail = name.replace(".", "/").rsplit("/", 1)[-1]
    if tail in writes:
        return "write"
    if tail in reads:
        return "read"
    return "write"


def _validate_rule(rule, index):
    if not isinstance(rule, dict):
        raise BoundaryError("القاعدة %d ليست كائنًا" % index)
    effect = rule.get("effect")
    if effect not in EFFECTS:
        raise BoundaryError(
            "القاعدة %d: effect يجب forbid أو permit" % index)
    when = rule.get("when") or {}
    if not isinstance(when, dict):
        raise BoundaryError("القاعدة %d: when يجب كائنًا" % index)
    for field in when:
        if field not in CONTEXT_FIELDS:
            raise BoundaryError(
                "القاعدة %d: حقل سياق مجهول %r (المسموح: %s)"
                % (index, field, ", ".join(CONTEXT_FIELDS)))
    return {"id": str(rule.get("id") or "rule-%d" % (index + 1)),
            "effect": effect, "when": dict(when),
            "reason": str(rule.get("reason") or "")}


def _matches(when, context):
    for field, pattern in when.items():
        value = context.get(field)
        if value is None:
            return False  # حقل غائب: القاعدة لا تنطبق، لا تُخمَّن
        if not fnmatch.fnmatchcase(str(value), str(pattern)):
            return False
    return True


def decide(rules, context):
    """قرار حدود: forbid أولًا، ثم permit، وغيابهما رفض.

    يعيد dict فيه allowed والقاعدة الحاسمة وسببها — الرفض بلا
    قاعدة مسماة رفضٌ لا يُدقَّق، فلا يحدث هنا.
    """
    if not isinstance(context, dict) or not context.get("tool"):
        raise BoundaryError("السياق يحتاج tool على الأقل")
    checked = [_validate_rule(r, i) for i, r in enumerate(rules or [])]
    ctx = dict(context)
    ctx.setdefault("intent", classify_tool(ctx["tool"]))
    for effect in EFFECTS:  # forbid قبل permit دائمًا
        for rule in checked:
            if rule["effect"] == effect and _matches(rule["when"], ctx):
                return {"allowed": effect == "permit",
                        "effect": effect, "rule": rule["id"],
                        "reason": rule["reason"] or (
                            "قاعدة %s %s" % (effect, rule["id"])),
                        "intent": ctx["intent"]}
    return {"allowed": False, "effect": "default-deny", "rule": None,
            "reason": "لا قاعدة permit تنطبق — الرفض هو الافتراضي",
            "intent": ctx["intent"]}


def what_if(rules, cases):
    """محاكاة قواعد مرشحة على حالات قبل اعتمادها — بلا أي أثر."""
    results = []
    for i, case in enumerate(cases or []):
        if not isinstance(case, dict):
            raise BoundaryError("الحالة %d ليست كائنًا" % i)
        verdict = decide(rules, case)
        expected = case.get("expect")
        row = {"case": i, "context": {k: case.get(k)
                                      for k in CONTEXT_FIELDS
                                      if case.get(k) is not None},
               "allowed": verdict["allowed"], "rule": verdict["rule"],
               "reason": verdict["reason"]}
        if expected is not None:
            row["expect"] = bool(expected)
            row["match"] = row["allowed"] == bool(expected)
        results.append(row)
    mismatches = [r["case"] for r in results
                  if r.get("match") is False]
    return {"results": results, "mismatches": mismatches,
            "ok": not mismatches}


def parse_allowlist(entries):
    """قائمة سماح مضيفين دقيقة: مضيف أو مضيف:منفذ فقط.

    مدخل بصيغة URL أو فيه * يوقف كل شيء ويسمّي نفسه — التسامح
    هنا يفتح بابًا لم يقصده أحد.
    """
    parsed = []
    for entry in entries or []:
        text = str(entry).strip()
        if not text:
            continue
        if "://" in text or "*" in text or "/" in text:
            raise BoundaryError(
                "مدخل قائمة سماح مرفوض %r: مضيف أو مضيف:منفذ فقط، "
                "بلا URL وبلا wildcards" % text)
        host, sep, port = text.rpartition(":")
        if sep and port.isdigit():
            parsed.append((host.lower(), int(port)))
        else:
            parsed.append((text.lower(), None))
    return parsed


def _canonical_host(host):
    """شكل قانوني للمقارنة: IP بديل يصير قانونيًا، والاسم مطبّعًا.

    محاولة رقمية فاسدة ترجع None (تُعامل خاصة/مرفوضة fail-closed).
    """
    try:
        literal = _strict.parse_ip_literal(host)
    except ValueError:
        return None
    if literal is not None:
        return str(literal)
    try:
        return _strict.normalize_host(host)
    except ValueError:
        return None


def _is_private(host):
    name = _canonical_host(host)
    if name is None:
        return True
    if (name == "localhost"
            or name.endswith((".localhost", ".local", ".internal",
                              ".home.arpa"))):
        return True
    bad_numeric = False
    literal = None
    try:
        literal = _strict.parse_ip_literal(name)
    except ValueError:
        bad_numeric = True
    if bad_numeric:
        return True
    if literal is None:
        return False
    # غير العام كله خاص هنا: CGNAT ومتعدد البث والمضمّن داخل
    # mapped/NAT64/SIIT والأشكال البديلة (0x7f000001 وأخواتها).
    return not _strict.is_public_ip(literal)


def endpoint_check(url, allowlist=None):
    """فحص تسجيل نقطة نهاية وكيل قبل قبولها.

    عام: مقبول. خاص: مرفوض إلا بمدخل دقيق في قائمة السماح.
    عنوان بيانات اعتماد سحابة: مرفوض دائمًا مهما كانت القائمة —
    إدراجه يسمح بالتسجيل عنده، لا يمنح الوكيل شيئًا، لكن عنوان
    الاعتماد نفسه لا يُسجَّل أبدًا.
    """
    parsed = urlparse(str(url or ""))
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return {"allowed": False, "host": parsed.hostname,
                "reason": "رابط نقطة نهاية غير صالح (http/https ومضيف)"}
    host = parsed.hostname.lower()
    canonical = _canonical_host(host)
    embedded = _strict.embedded_ipv4(host)
    if (host in METADATA_HOSTS or canonical in METADATA_HOSTS
            or (embedded is not None
                and str(embedded) in METADATA_HOSTS)):
        return {"allowed": False, "host": host,
                "reason": "عنوان بيانات اعتماد سحابة — مرفوض دائمًا"}
    if not _is_private(host):
        return {"allowed": True, "host": host,
                "reason": "مضيف عام"}
    port = parsed.port
    for allowed_host, allowed_port in parse_allowlist(allowlist):
        if _canonical_host(allowed_host) == canonical \
                and canonical is not None and (allowed_port is None
                                     or allowed_port == port):
            return {"allowed": True, "host": host,
                    "reason": "عنوان خاص مدرج بدقة في قائمة السماح"}
    return {"allowed": False, "host": host,
            "reason": "عنوان خاص غير مدرج في قائمة السماح"}


def audit_line(verdict, context, secret_length=None):
    """سطر تدقيق واحد: القرار وقاعدته، والسر بطوله فقط لا بقيمته."""
    row = {"tool": context.get("tool"),
           "initiator": context.get("initiator"),
           "allowed": bool(verdict.get("allowed")),
           "rule": verdict.get("rule"),
           "reason": verdict.get("reason")}
    if secret_length is not None:
        row["secret_length"] = int(secret_length)
    return json.dumps(row, ensure_ascii=False, sort_keys=True, allow_nan=False)


def load_rules(path):
    with open(os.path.expanduser(path), encoding="utf-8") as fh:
        data = json.load(fh)
    rules = data.get("rules") if isinstance(data, dict) else data
    if not isinstance(rules, list):
        raise BoundaryError("ملف القواعد: قائمة أو كائن فيه rules")
    return rules
