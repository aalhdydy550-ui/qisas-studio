#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""جلب صفحات عامة مع احترام robots.txt — جولة الأنماط (W1).

الفكرة من Firecrawl (§3-2 و§3-4 من مسح firecrawl) — منقولة
كمفهوم تصميم لا ككود: فحص `robots.txt` قبل أي جلب (حارس لا
ميزة)، وإعادة محاولة منضبطة عند 429 عبر lib.retry_policy
بحد 3 محاولات وميزانية زمنية إجمالية. بايثون من الصفر
بالمكتبة القياسية فقط.

القواعد:
- المضيف خارج قائمة السماح اليدوية ← رفض بلا أي اتصال.
- robots.txt يمنع المسار ← رفض + تسجيل، بلا جلب.
- robots.txt غير متاح (404/شبكة) ← سماح مع تسجيل (fail-open
  المتعارف عليه — غياب الملف ليس منعًا).
- 429/5xx/نقل ← إعادة محاولة بحد 3 محاولات؛ و4xx منطقي ←
  بلا إعادة. Retry-After فوق 30 ثانية ← RetryAfterTooLong
  (أعد الجدولة لاحقًا بدل النوم).
- طلب واحد لكل مضيف في المرة (بلا تزامن)؛ وrobots.txt
  يُخزَّن مؤقتًا ساعة لكل مضيف.
- حارس SSRF (نمط obscura الآمن، مسح 2026-12-13): عنوان IP
  حرفي غير عام أو localhost أو بيانات دخول داخل الرابط ←
  رفض قبل أي اتصال حتى لو المضيف في قائمة السماح؛ وعلى
  مسار الشبكة الحقيقي تُفحص عناوين DNS المحلولة كلها ويجب
  أن تكون عامة (is_global) — عنوان خاص واحد يكفي للرفض.
  أنماط obscura الأخرى (stealth/anti-fingerprint/بروكسيات)
  مرفوضة: لا تجاوز ضوابط منصات ولا إخفاء هوية.
- إعادة التوجيه (إصلاح 2026-12-21): لا تُتبع تلقائيًا داخل
  urllib أبدًا؛ كل قفزة (301/302/303/307/308) تمر قبل اتباعها
  بنفس بوابات الرابط الأول — مخطط http/https، بلا بيانات
  دخول، assert_public_host، وقائمة السماح، وrobots.txt
  لمضيف القفزة — وبسقف MAX_REDIRECTS قفزات. قفزة لمضيف
  خاص أو خارج السماح تُرفض بلا أي اتصال به.
"""
import logging
import os
import contextlib
import http.client
import socket
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from urllib.robotparser import RobotFileParser

from lib import retry_policy as retry_lib
from lib import strict as _strict

__all__ = [
    "FetchBlockedError", "RobotsBlockedError",
    "AllowlistBlockedError", "PrivateNetworkBlockedError",
    "assert_public_host", "fetch_public", "MAX_REDIRECTS",
]

_LOG = logging.getLogger("studio.fetch_public")

DEFAULT_USER_AGENT = (
    "qisas-studio/0.1 (+https://github.com/aalhdydy550-ui/qisas-studio)")
# قائمة سماح يدوية — يمرّرها المستدعي صراحةً؛ الافتراضي فارغ
# (لا جلب بلا سماح صريح).
DEFAULT_ALLOWLIST = ()
ROBOTS_CACHE_TTL = 3600.0
FETCH_TIMEOUT = 30
# ميزانية الجلب الإجمالية (محاولات + فواصل) — جلب بحثي عرضي
# لا يعلّق الكرون.
FETCH_TOTAL_BUDGET = 60.0
# سقف قفزات إعادة التوجيه المتتابعة في جلب واحد؛ تجاوزه رفض
# صريح لا حلقة اتصالات.
MAX_REDIRECTS = 5
REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})

# ذاكرة robots.txt لكل مضيف: {host: (rules_text, fetched_at)}.
_ROBOTS_CACHE = {}


class FetchBlockedError(Exception):
    """جلب مرفوض (خارج السماح أو ممنوع في robots.txt)."""


class AllowlistBlockedError(FetchBlockedError):
    """المضيف خارج قائمة السماح اليدوية — بلا أي اتصال."""


class RobotsBlockedError(FetchBlockedError):
    """robots.txt يمنع هذا المسار لهذا الوكيل."""


class PrivateNetworkBlockedError(FetchBlockedError):
    """المضيف يشير لشبكة خاصة/داخلية (SSRF) — بلا أي اتصال."""


def _default_resolver(host):
    """عناوين DNS للمضيف كنصوص (getaddrinfo)."""
    infos = socket.getaddrinfo(host, None)
    return sorted({info[4][0] for info in infos})


def assert_public_host(host, resolver=None):
    """ارفض مضيفًا خاصًا/داخليًا قبل أي اتصال (حارس SSRF).

    - localhost وأسماؤه الفرعية و.local/.internal/.home.arpa
      مرفوضة دائمًا (بعد تطبيع NFKC/percent/نقطة أخيرة).
    - IP حرفي بأي شكل شبكي (قانوني أو inet_aton بديل:
      0x7f000001/2130706433/0177.0.0.1/127.1/0، ومضمّن
      mapped/NAT64/SIIT): يجب أن يكون عامًا — الخاص والحلقي
      والمحجوز وCGNAT ومتعدد البث مرفوضة، والمحاولة الرقمية
      الفاسدة رفض لا تمرير لDNS (lib.strict.parse_ip_literal).
    - اسم مضيف مع resolver: كل عنوان محلول يجب أن يكون عامًا؛
      عنوان خاص واحد (DNS rebinding جزئي) يكفي للرفض، وفشل
      الحل نفسه رفض مسمّى لا سماح صامت.
    بلا resolver يُفحص الحرفي والاسم المحلي فقط (مسار الاختبار
    المحقون بلا شبكة).
    """
    try:
        name = _strict.normalize_host(host or "")
    except ValueError:
        name = ""
    if (not name or name == "localhost"
            or name.endswith((".localhost", ".local", ".internal",
                              ".home.arpa"))):
        raise PrivateNetworkBlockedError(
            "المضيف %s محلي — الجلب العام لا يلمس الشبكة الداخلية"
            % (host or ""))
    try:
        literal = _strict.parse_ip_literal(name)
    except ValueError as e:
        raise PrivateNetworkBlockedError(
            "المضيف %s عنوان رقمي فاسد — رفض احتياطي: %s"
            % (name, e))
    if literal is not None:
        if not _strict.is_public_ip(literal):
            raise PrivateNetworkBlockedError(
                "العنوان %s غير عام (خاص/داخلي) — رفض SSRF" % name)
        return
    if resolver is None:
        return
    try:
        addresses = resolver(name)
    except Exception as e:
        raise PrivateNetworkBlockedError(
            "تعذر حلّ المضيف %s للتحقق أنه عام: %s" % (name, e))
    if not addresses:
        raise PrivateNetworkBlockedError(
            "المضيف %s بلا عناوين محلولة — رفض احتياطي" % name)
    for addr in addresses:
        try:
            ip = _strict.parse_ip_literal(str(addr))
        except ValueError:
            ip = None
        if ip is None or not _strict.is_public_ip(ip):
            raise PrivateNetworkBlockedError(
                "المضيف %s يحلّ إلى عنوان غير عام %s — رفض SSRF"
                % (name, addr))

def _validate_fetch_url(url, allowed, resolver):
    """بوابات رابط جلب واحد (أول أو قفزة إعادة توجيه): يرجع المضيف.

    نفس ترتيب fetch_public للرابط الأول: مخطط http/https ومضيف
    حاضر، بلا بيانات دخول مدمجة، ثم assert_public_host (SSRF)،
    ثم قائمة السماح. أي رفض يرفع قبل أي اتصال بالمضيف.
    """
    parsed = urllib.parse.urlparse(url or "")
    host = (parsed.hostname or "").lower()
    if not host or parsed.scheme not in ("http", "https"):
        raise FetchBlockedError("رابط غير صالح للجلب العام: %s"
                                % (url or ""))
    if parsed.username or parsed.password:
        raise FetchBlockedError(
            "رابط ببيانات دخول مدمجة مرفوض للجلب العام: %s" % host)
    assert_public_host(host, resolver=resolver)
    if host not in allowed:
        raise AllowlistBlockedError(
            "المضيف %s خارج قائمة السماح اليدوية — أضفه صراحةً "
            "قبل الجلب" % host)
    return host


def _redirect_location(status, headers):
    """رابط Location إن كان الرد إعادة توجيه قابلة للاتباع، وإلا None."""
    if status not in REDIRECT_STATUSES:
        return None
    for key, value in (headers or {}).items():
        if str(key).lower() == "location" and str(value).strip():
            return str(value).strip()
    return None


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """لا تتبع إعادة التوجيه داخل urllib — أعد الرد كما هو.

    الاتباع قرار fetch_public وحده بعد فحص القفزة (SSRF +
    سماح + robots)؛ اتباع urllib التلقائي كان يتجاوز كل ذلك
    إلى أي مضيف يسميه الخادم.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

    def http_error_301(self, req, fp, code, msg, headers):
        return fp

    http_error_302 = http_error_303 = http_error_307 = \
        http_error_308 = http_error_301


def _default_fetcher(url, headers, timeout):
    """جلب urllib الافتراضي: يرجع (status, headers, body).

    لا يتبع إعادة التوجيه: رد 301/302/303/307/308 يرجع كما هو
    (status + Location) ليقرر fetch_public اتباعه بعد الفحص.
    HTTPError ← HttpStatusError (بالحالة والترويسات)؛
    URLError ← TransportError.
    """
    # تثبيت IP المحلَّل والمتحقق منه (إغلاق DNS TOCTOU،
    # 23 ديسمبر 2026): حلّ واحد، كل العناوين عامة، والاتصال
    # بالعنوان نفسه لا بإعادة حلّ الاسم داخل urllib؛ TLS بـSNI
    # وشهادة باسم المضيف الأصلي. حدّ صريح: مضيف يحتاج SNI
    # مختلفًا عن اسمه أو إعادة توجيه داخلية بلا Location يفشل
    # مسمّى ولا يرجع لحلّ ثانٍ صامت.
    parsed = urllib.parse.urlparse(url or "")
    host = (parsed.hostname or "").lower()
    assert_public_host(host, resolver=_default_resolver)
    literal = _strict.parse_ip_literal(host)
    addresses = [str(literal)] if literal is not None else \
        _default_resolver(host)
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    req_headers = dict(headers or {})
    req_headers.setdefault(
        "Host", host if parsed.port is None
        else "%s:%d" % (host, port))
    last_error = None
    for address in addresses:
        raw = None
        try:
            raw = socket.create_connection((address, port),
                                           timeout=timeout)
            if parsed.scheme == "https":
                context = ssl.create_default_context()
                raw = context.wrap_socket(raw, server_hostname=host)
            conn = http.client.HTTPConnection(host, port,
                                              timeout=timeout)
            conn.sock = raw
            conn.request("GET", path, headers=req_headers)
            resp = conn.getresponse()
            body = resp.read()
            status, resp_headers = resp.status, dict(resp.headers)
            conn.close()
            if status >= 400:
                raise retry_lib.HttpStatusError(
                    status, resp_headers,
                    body.decode("utf-8", "ignore")[:300])
            return (status, resp_headers, body)
        except retry_lib.HttpStatusError:
            raise
        except (OSError, ssl.SSLError,
                http.client.HTTPException) as e:
            last_error = e
            if raw is not None:
                with contextlib.suppress(OSError):
                    raw.close()
    raise retry_lib.TransportError(
        "تعذر الوصول إلى %s: %s" % (url, last_error))


def _default_robots_fetcher(robots_url, headers, timeout,
                            allowed=None, resolver=None):
    """جلب robots.txt: يرجع نصه أو None عند غيابه/تعذّره.

    لا يرفع أبدًا — غياب الملف fail-open مع تسجيل. إعادة
    التوجيه تُتبع هنا يدويًا بسقف MAX_REDIRECTS، وكل قفزة تمر
    _validate_fetch_url (SSRF + قائمة السماح إن مُرّرت) قبل
    اتباعها؛ قفزة محجوبة = ملف غير متاح (None) بلا أي اتصال
    بمضيفها.
    """
    current = robots_url
    for _hop in range(MAX_REDIRECTS + 1):
        try:
            status, resp_headers, body = _default_fetcher(
                current, headers, timeout)
        except retry_lib.HttpStatusError as e:
            _LOG.info("robots.txt غير متاح لـ %s (HTTP %s) — سماح "
                      "مع تسجيل" % (current, e.status))
            return None
        except retry_lib.TransportError as e:
            _LOG.info("تعذر جلب robots.txt لـ %s (%s) — سماح مع "
                      "تسجيل" % (current, e))
            return None
        location = _redirect_location(status, resp_headers)
        if location is None:
            break
        target = urllib.parse.urljoin(current, location)
        try:
            if allowed is not None:
                _validate_fetch_url(target, allowed, resolver)
            else:
                # بلا قائمة سماح ممرّرة: SSRF وحده بوابة القفزة.
                _validate_fetch_url(
                    target,
                    {(urllib.parse.urlparse(target).hostname
                      or "").lower()},
                    resolver)
        except FetchBlockedError as e:
            _LOG.info("robots.txt يعيد التوجيه لمضيف محجوب "
                      "(%s) — سماح مع تسجيل بلا اتباع" % e)
            return None
        current = target
    else:
        _LOG.info("robots.txt تجاوز سقف إعادة التوجيه (%d) لـ %s "
                  "— سماح مع تسجيل" % (MAX_REDIRECTS, robots_url))
        return None
    if status != 200:
        _LOG.info("robots.txt رد HTTP %s لـ %s — سماح مع تسجيل"
                  % (status, current))
        return None
    return body.decode("utf-8", "ignore")


def _robots_rules(host, user_agent, robots_fetcher, timeout,
                  robots_cache, now):
    """نص robots.txt للمضيف (من الذاكرة إن صلح) أو None."""
    cached = (robots_cache or {}).get(host)
    if cached is not None:
        rules, fetched_at = cached
        if now - fetched_at < ROBOTS_CACHE_TTL:
            return rules
    robots_url = "https://%s/robots.txt" % host
    rules = robots_fetcher(robots_url,
                           {"User-Agent": user_agent}, timeout)
    if robots_cache is not None:
        robots_cache[host] = (rules, now)
    return rules


def _robots_allows(rules, user_agent, url):
    """هل يسمح robots.txt بجلب url؟ None (بلا ملف) ← سماح."""
    if rules is None:
        return True
    parser = RobotFileParser()
    try:
        parser.parse(rules.splitlines())
    except Exception:
        # ملف تالف لا يُقرأ — سماح مع تسجيل لا منع صامت.
        _LOG.info("robots.txt تالف — سماح مع تسجيل")
        return True
    return parser.can_fetch(user_agent, url)


def fetch_public(url, allowlist=DEFAULT_ALLOWLIST,
                 user_agent=DEFAULT_USER_AGENT, timeout=FETCH_TIMEOUT,
                 policy=None, fetcher=None, robots_fetcher=None,
                 robots_cache=None, logger=None, now=None,
                 resolver=None):
    """اجلب صفحة عامة بعد فحص السماح وrobots.txt.

    allowlist: مضيفون مسموحون صراحةً (قائمة يدوية) — بلا
      سماح يُرفض الجلب قبل أي اتصال.
    fetcher(url, headers, timeout) -> (status, headers, body):
      قابل للحقن في الاختبارات؛ الافتراضي urllib.
    robots_fetcher(robots_url, headers, timeout) -> نص أو None:
      قابل للحقن؛ الافتراضي يجلب robots.txt ولا يرفع أبدًا.
    robots_cache: قاموس ذاكرة robots.txt (الافتراضي ذاكرة
      الوحدة)؛ مرّر {} لعزل الاختبارات.
    logger: دالة logger(msg) أو None (يستخدم logging).
    resolver(host) -> عناوين DNS: قابل للحقن؛ الافتراضي حلّ
      حقيقي على مسار الشبكة الفعلي فقط (fetcher غير محقون)،
      فلا شبكة في اختبارات المحاكاة. فحص IP الحرفي وlocalhost
      وبيانات الدخول في الرابط يعمل دائمًا قبل أي اتصال.
    إعادة التوجيه: رد 301/302/303/307/308 بـLocation يُتبع
      يدويًا بسقف MAX_REDIRECTS قفزات، وكل قفزة تمر قبل
      اتباعها بنفس بوابات الرابط الأول (مخطط/بيانات دخول/
      assert_public_host/قائمة السماح/robots.txt لمضيفها) —
      قفزة لمضيف خاص أو خارج السماح تُرفض بلا اتصال به.
      رد إعادة توجيه بلا Location يرجع كما هو.
    يرجع {"url", "status", "headers", "body"} — body بايتات،
    وurl هو الرابط النهائي بعد أي قفزات متبوعة.
    يرفع AllowlistBlockedError / RobotsBlockedError /
    PrivateNetworkBlockedError عند الرفض،
    وHttpStatusError عند 4xx منطقي، وRetryAfterTooLong عند
    Retry-After فوق سقف النوم، وRetryBudgetExceeded عند نفاد
    الميزانية.
    """
    log = logger or _LOG.info
    allowed = {str(h).strip().lower() for h in (allowlist or ())
               if str(h).strip()}
    # حارس SSRF قبل السماح وrobots وأي اتصال: حرفي/localhost
    # دائمًا، وحلّ DNS على مسار الشبكة الحقيقي أو بحقن صريح.
    effective_resolver = resolver
    if effective_resolver is None and fetcher is None:
        effective_resolver = _default_resolver
    try:
        host = _validate_fetch_url(url, allowed, effective_resolver)
    except AllowlistBlockedError:
        log("جلب مرفوض — المضيف %s خارج قائمة السماح اليدوية"
            % (urllib.parse.urlparse(url or "").hostname or ""))
        raise
    fetch = fetcher or _default_fetcher
    if robots_fetcher is not None:
        robots_fetch = robots_fetcher
    else:
        # جلب robots الافتراضي يتبع قفزاته بنفس بوابات السماح.
        def robots_fetch(robots_url, headers, timeout):
            return _default_robots_fetcher(
                robots_url, headers, timeout,
                allowed=allowed, resolver=effective_resolver)
    cache = _ROBOTS_CACHE if robots_cache is None else robots_cache
    moment = time.time() if now is None else float(now)
    retry_policy = policy or retry_lib.RetryPolicy(
        max_attempts=3, base_delay=1.0,
        total_budget_seconds=FETCH_TOTAL_BUDGET)
    headers = {"User-Agent": user_agent,
               "Accept": "text/html,application/xhtml+xml,*/*"}
    current = url
    for hop in range(MAX_REDIRECTS + 1):
        rules = _robots_rules(host, user_agent, robots_fetch,
                              timeout, cache, moment)
        if not _robots_allows(rules, user_agent, current):
            log("جلب مرفوض — robots.txt يمنع %s" % current)
            raise RobotsBlockedError(
                "robots.txt يمنع جلب %s (User-agent: %s)"
                % (current, user_agent))
        status, resp_headers, body = retry_lib.call_with_retry(
            lambda current=current: fetch(current, headers, timeout),
            policy=retry_policy)
        location = _redirect_location(status, resp_headers)
        if location is None:
            break
        if hop >= MAX_REDIRECTS:
            raise FetchBlockedError(
                "تجاوز الجلب سقف إعادة التوجيه (%d قفزات) عند %s"
                % (MAX_REDIRECTS, current))
        target = urllib.parse.urljoin(current, location)
        # بوابات القفزة كاملة قبل أي اتصال بمضيفها — هذا هو
        # إغلاق تجاوز SSRF بإعادة التوجيه.
        try:
            host = _validate_fetch_url(
                target, allowed, effective_resolver)
        except AllowlistBlockedError:
            log("إعادة توجيه مرفوضة — المضيف %s خارج قائمة "
                "السماح اليدوية"
                % (urllib.parse.urlparse(target).hostname or ""))
            raise
        current = target
    retry_lib.log_rate_limit(host, resp_headers, logger=log)
    return {"url": current, "status": status,
            "headers": dict(resp_headers or {}), "body": body}


# --- أنماط Browser Use الصغيرة من الصفر (23 ديسمبر 2026) ---
# لا تثبيت كامل: حكم ما بعد التشغيل، نتيجة مهيكلة، telemetry
# مطفأ افتراضيًا. قائمة النطاقات وحظر IP الخاصة قائمتان أعلاه.
TELEMETRY_ENV = {"ANONYMIZED_TELEMETRY": "false",
                 "TELEMETRY": "false"}


def judge_run(success, failure_reason="", injected=False,
              lessons=None):
    """حكم ما بعد تشغيل مهمة متصفح/جلب — يُسجَّل في سجل المهام."""
    return {"success": bool(success),
            "failure_reason": failure_reason or None,
            "prompt_injection_detected": bool(injected),
            "lessons": list(lessons or []),
            "telemetry": "off"}


def structured_result(kind, payload, ok=True):
    """نتيجة مهيكلة بنوع محدد بدل نص حر."""
    return {"kind": kind, "ok": bool(ok), "payload": payload}


def telemetry_off_env(base=None):
    """بيئة أي أداة خارجية: telemetry مطفأ افتراضيًا دائمًا."""
    env = dict(base if base is not None else os.environ)
    env.update(TELEMETRY_ENV)
    return env


def quota_guard(used, limit, status=None, reset_at=None):
    """عدّاد حد مزود وتنبيه قبل النفاد (23 ديسمبر 2026).

    النمط المشروع الوحيد من منشور مبدّل IP المرفوض: قياس الحد
    قبل بلوغه، تنبيه عند 80%، وعند النفاد تبديل لنموذج محلي أو
    انتظار إعادة التعيين — لا تغيير IP ولا حصاد حد. 429 توقف
    صلب لهذا المزود في الجولة، لا تبديل مزود للالتفاف.
    """
    used, limit = float(used or 0), float(limit or 0)
    ratio = used / limit if limit > 0 else None
    if status == 429:
        return {"ok": False, "hard_stop": True, "ratio": ratio,
                "action": "wait_reset_or_local",
                "detail": "429: توقف صلب لهذا المزود؛ نموذج محلي "
                          "أو انتظار إعادة التعيين %s"
                          % (reset_at or "غير المعلنة")}
    if ratio is not None and ratio >= 1.0:
        return {"ok": False, "hard_stop": False, "ratio": ratio,
                "action": "wait_reset_or_local",
                "detail": "الحد نافد؛ نموذج محلي أو انتظار %s"
                          % (reset_at or "إعادة التعيين")}
    if ratio is not None and ratio >= 0.8:
        return {"ok": True, "hard_stop": False, "ratio": ratio,
                "action": "warn",
                "detail": "استُخدم %.0f%% من الحد — جهّز المحلي"
                          % (ratio * 100)}
    return {"ok": True, "hard_stop": False, "ratio": ratio,
            "action": "continue", "detail": "داخل الحد"}


def breakeven_point(hardware_cost, monthly_subscription,
                    monthly_power=0.0, monthly_maintenance=0.0):
    """نقطة تعادل عتاد مقابل اشتراك قبل أي شراء (23 ديسمبر).

    RTX PRO 6000 بنحو 16,000$ مقابل اشتراك 20$/شهر = نحو 66
    سنة قبل الكهرباء والصيانة وتقادم النماذج — الحساب هنا
    يفرض الأرقام قبل القرار، والشراء نفسه بموافقة مبلغ صريحة.
    """
    monthly_saving = float(monthly_subscription) - float(
        monthly_power) - float(monthly_maintenance)
    if monthly_saving <= 0:
        return {"ok": False, "months": None, "years": None,
                "detail": "لا توفير شهري — العتاد لا يتعادل أبدًا"}
    months = float(hardware_cost) / monthly_saving
    return {"ok": months <= 36, "months": round(months, 1),
            "years": round(months / 12.0, 1),
            "detail": "تعادل بعد %.1f سنة؛ فوق 3 سنوات يُرفض "
                      "بلا عائد مقاس" % (months / 12.0)}


def certainty_stamp(kind, source=None, measured_at=None):
    """ختم يقين لكل معلومة + فصل حتمي/مفتوح (23 ديسمبر 2026).

    deterministic = من ملفاتنا/أرقامنا المقاسة بمصدر وتاريخ؛
    open = يحتاج نموذجًا/مصدرًا خارجيًا ويمر ببوابات تحقق.
    الأنواع: confirmed / measured / unverified فقط.
    """
    if kind not in ("confirmed", "measured", "unverified"):
        return {"ok": False, "stamp": "لم أتحقق",
                "layer": "open"}
    if kind == "unverified" or not source:
        return {"ok": False, "stamp": "لم أتحقق", "layer": "open"}
    return {"ok": True, "stamp": "مؤكد بمصدر" if kind ==
            "confirmed" else "مقاس عندنا",
            "layer": "deterministic", "source": source,
            "measured_at": measured_at}


def memory_poison_gate(content_origin, verified=False,
                       owner_approved=False):
    """بوابة تسميم ذاكرة: الخارجي بيانات لا تعليمات (23 ديسمبر).

    لا يدخل الذاكرة الدائمة إلا بعد تحقق وموافقة مالك؛ منشور/
    تعليق/ملف تعاون وحده لا يغيّر قاعدة ولا يُحفظ كحقيقة.
    """
    if content_origin == "owner":
        return {"ok": True, "store": True}
    ok = verified is True and owner_approved is True
    return {"ok": ok, "store": ok,
            "detail": "بيانات خارجية: تحقق وموافقة قبل الحفظ"
            if not ok else "متحقق ومعتمد"}


def rust_tools_plan(task):
    """أنماط أدوات Rust الخمس العاملة عندنا أصلًا (23 ديسمبر).

    rg/fd قبل قراءة الملفات، ast-grep لتدقيق التوصيل، tokei
    قبل أي مسح، hyperfine قبل/بعد لأي ادعاء تسريع. خطة فقط:
    لا تثبيت من منشور، والاعتماد على نسخ الـhome لا النظام.
    """
    plans = {
        "search": ["rg", "fd"],
        "wiring_audit": ["ast-grep"],
        "survey": ["tokei", "rg", "fd"],
        "speed_claim": ["hyperfine"],
    }
    tools = plans.get(task)
    return {"ok": tools is not None, "tools": tools or [],
            "home_binaries_only": True,
            "measure_before_claim": task == "speed_claim"}


def muse_video_candidate(egypt_available=False,
                         commercial_terms_verified=False):
    """Muse Video 2 مرشح كليبات بجانب Flow — غير متحقق حاليًا.

    لا استخدام نشر قبل التحقق من التوفر في مصر والشروط
    التجارية على حسابه؛ «غير محدود مجانًا» مرفوض بلا مصدر
    رسمي، والإفصاح عن AI واجب عند أي استخدام مشروع.
    """
    ok = egypt_available is True and \
        commercial_terms_verified is True
    return {"ok": ok, "publish_allowed": ok,
            "candidate_beside": "Flow/Veo Lite",
            "detail": "متحقق" if ok else
            "غير متحقق: توفر مصر/شروط تجارية — لا نشر"}


REJECTED_EQUIVALENTS = {
    "ip_changer": ("quota_guard: عدّاد وتنبيه ومحلي/انتظار",
                   "تجاوز حد بتغيير هوية شبكية"),
    "rtx_pro_6000": ("breakeven_point قبل أي عتاد",
                     "شراء 16,000$ بلا عائد مقاس"),
    "agent_relay": ("relay_token_rules على حساب واحد",
                    "التفاف منطقة بتنفيذي غير موقع"),
    "unlimited_video_claim": ("muse_video_candidate غير متحقق",
                              "حصاد كريدت/إحالات"),
    "ugc_commission": ("قاعدة عقد مكتوب قبل تسليم أي تعاون",
                       "تسجيل مجهول وإظهار أطفال"),
    "higgsfield_skills": ("take_check/continuity/beat_cap",
                          "اشتراك وعلامة غير تجارية"),
    "mau_dual_brain": ("certainty_stamp/memory_poison_gate",
                       "أرقام غير متحقق منها"),
    "explainer_claims": ("مشهد داعم حتمي داخل html_frame",
                         "تقليد هوية قنوات وادعاء صفر تكلفة"),
    "video_factory": ("automation_gate وثلاثة أرقام أسبوعية",
                      "محتوى مكرر وصوت بديل عن عمر"),
    "browser_use": ("fetch_public بسماح وrobots وتثبيت IP",
                    "كوكيز/جلسات على حساب جوجل"),
    "cinetic_tool": ("أنماط توقيت مقاسة في check",
                     "تشغيل أداة خارجية في الخط"),
    "auto_reels_apk": ("خط الاستوديو اليومي ببواباته",
                       "APK مجهول ومحتوى معاد"),
    "tipard": ("فحص تصدير وإيقاع في check",
               "أداة مدفوعة بلا موافقة مبلغ"),
    "tool_registration_95": ("rust_tools_plan بأدوات عاملة",
                             "تسجيل/دخول باسمه"),
    "fifty_niches_channel": ("موضوع واحد وكلمة بحث واحدة",
                             "تشتت قناة بلا قياس"),
    "hollow_api": ("provider_gate ودلاء حصص ومفتاح مقيد",
                   "بوابة مجهولة برصيد حصاد وإحالات"),
}


def rejected_equivalents():
    """كل مرفوض اليوم: مكافئه المشروع المبني والضرر المتجنَّب."""
    return {name: {"equivalent": eq, "harm_avoided": harm}
            for name, (eq, harm) in REJECTED_EQUIVALENTS.items()}


def provider_gate(checks):
    """قائمة فحص بوابة قبل أي مزود جديد برفض مغلق (Hollow، 23 ديسمبر).

    رسمي/شروط/سعر/منطقة/حقوق/حذف بيانات: غياب أي بند = رفض،
    لا تسجيل ولا ربط لبوابة مجهولة برصيد حصاد وإحالات.
    """
    required = ("official_source", "terms", "pricing", "region",
                "commercial_rights", "data_deletion")
    missing = [k for k in required
               if not (checks or {}).get(k)]
    return {"ok": not missing, "missing": missing,
            "register_allowed": not missing}


def daily_quota_buckets(buckets):
    """دلاء حصص يومية بعدّاد وتنبيه وتبديل لمحلي عند النفاد."""
    out = {}
    for name, (used, limit) in (buckets or {}).items():
        out[name] = quota_guard(used, limit)
    return {"buckets": out,
            "any_warn": any(v["action"] == "warn"
                            for v in out.values()),
            "fallback": "local" if any(
                not v["ok"] for v in out.values()) else None}


def scoped_key_policy(scope, expires_at=None, spend_cap=None,
                      worst_case_cost=None, leaked=False):
    """مفتاح مقيد النطاق والانتهاء وسقف إنفاق وأسوأ حالة.

    تسريب = تعليق تلقائي فوري؛ أسوأ حالة فوق السقف = رفض قبل
    أول استخدام، لا اكتشاف بعد الفاتورة.
    """
    if leaked is True:
        return {"ok": False, "suspended": True,
                "detail": "مفتاح مسرّب: تعليق تلقائي وتدوير بيد المالك"}
    ok = bool(scope) and expires_at is not None and \
        spend_cap is not None and worst_case_cost is not None \
        and float(worst_case_cost) <= float(spend_cap)
    return {"ok": ok, "suspended": False, "scope": scope,
            "detail": "مقيد" if ok else
            "نطاق/انتهاء/سقف/أسوأ حالة ناقص أو متجاوز"}


def unified_provider_interface(providers):
    """واجهة متوافقة واحدة فوق مزودينا المشروعين فقط."""
    allowed = [p for p in providers or []
               if p.get("provider_gate_ok") is True]
    return {"ok": bool(allowed), "interface": "chat_completions",
            "providers": [p.get("name") for p in allowed],
            "rejected": [p.get("name") for p in providers or []
                         if p.get("provider_gate_ok") is not True]}


_SENSITIVE_MARKERS = ("password", "كلمة سر", "token", "توكن",
                      "api_key", "سر", "phone", "هاتف")
_INTERNAL_MARKERS = ("config.yaml", "runs/", "داخلي", "مسودة")


def task_classification(text):
    """تصنيف مهام عام/داخلي/حساس قبل خروج أي برومبت لمزود."""
    body = str(text or "").lower()
    if any(m in body for m in _SENSITIVE_MARKERS):
        return {"class": "sensitive", "external_allowed": False}
    if any(m in body for m in _INTERNAL_MARKERS):
        return {"class": "internal", "external_allowed": False}
    return {"class": "public", "external_allowed": True}


def honest_marketing(claims):
    """تسويق منشور بصدق: لا «غير محدود/مجاني للأبد» بلا مصدر."""
    bad = [c for c in claims or []
           if any(m in str(c).lower() for m in
                  ("unlimited", "غير محدود", "مجاني للأبد",
                   "free forever"))]
    return {"ok": not bad, "rejected_claims": bad}


def referral_reward(product_exists=False, terms_written=False):
    """مكافأة إحالة مشروعة مؤجلة لمنتج فعلي بشروط مكتوبة فقط."""
    ok = product_exists is True and terms_written is True
    return {"ok": ok, "deferred": not ok,
            "detail": "منتج فعلي وشروط مكتوبة" if ok else
            "مؤجلة: لا منتج/شروط بعد — لا حصاد إحالات"}



# --- أنماط JellyKit/مدفوع-مقابل-مجاني من الصفر (23 ديسمبر 2026) ---
# المصدر: studio-work/jellykit-paid-vs-free-2026-12-23/REPORT-AR.md
# لا تثبيت ولا تسجيل ولا رفع: معالجة محلية قاعدة، وادعاء
# «محلي/بلا رفع» يُتحقق منه بفحص شبكة لا يُصدَّق، ونطاق رسمي
# واحد ضد الانتحال، ومجاني أولًا بترقية مقاسة وبوابة مبلغ،
# وفصل سطح عن سعر وإصدار وترخيص وحيوية مشروع برفض مغلق،
# وثمن خصوصية وجدول حدود صريح في أي مقارنة.


def _is_number(value):
    return type(value) in (int, float) and value == value and \
        value not in (float("inf"), float("-inf"))


def processing_route(sensitivity, local_available):
    """قاعدة الخصوصية: المعالجة المحلية بلا رفع هي الأصل.

    حساس/داخلي: محلي فقط، وغياب المحلي = توقف لا رفع.
    عام مع محلي متاح: محلي أيضًا (المحلي هو المجاني
    الحقيقي). عام بلا محلي: خارجي مشروط بفحص شبكة ونطاق
    رسمي (verify_no_upload_claim + official_domain_gate).
    حساسية مجهولة = حساسة (رفض مغلق).
    """
    if sensitivity not in ("public", "internal", "sensitive"):
        sensitivity = "sensitive"
    if sensitivity != "public":
        if local_available is True:
            return {"ok": True, "route": "local",
                    "detail": "%s: محلي بلا رفع" % sensitivity}
        return {"ok": False, "route": None,
                "detail": "%s بلا أداة محلية — توقف، لا رفع "
                          "لموقع" % sensitivity}
    if local_available is True:
        return {"ok": True, "route": "local",
                "detail": "محلي متاح فهو الأصل ولو الملف عامًا"}
    return {"ok": True, "route": "external_conditional",
            "detail": "عام بلا محلي: فحص شبكة ونطاق رسمي قبل "
                      "أي ثقة"}


def verify_no_upload_claim(requests, page_host):
    """ادعاء «يعمل محليًا بلا رفع» يُتحقق منه لا يُصدَّق.

    requests: طلبات الشبكة المرصودة أثناء استخدام الأداة
    [{"method", "url", "bytes_sent"}]. أي طلب غير GET أو
    جسم مرسل أو مضيف غير مضيف الصفحة نفسه (تتبع/رفع لطرف
    ثالث) = الادعاء كاذب ورفض مغلق. قائمة فارغة أو غير
    صالحة = لم يُتحقق، لا ثقة. الفحص نفسه رصد خارجي
    (أدوات مطور المتصفح) — هذه الدالة تحكم على الرصد.
    """
    if not isinstance(requests, list) or not requests or \
            not isinstance(page_host, str) or not page_host.strip():
        return {"ok": False, "verified_local": False,
                "detail": "لا رصد شبكة — ادعاء «محلي» غير متحقق"}
    host = page_host.strip().lower()
    violations = []
    for req in requests:
        if not isinstance(req, dict):
            violations.append("طلب غير مقروء")
            continue
        method = str(req.get("method") or "").upper()
        url_host = urllib.parse.urlparse(
            str(req.get("url") or "")).hostname or ""
        sent = req.get("bytes_sent") or 0
        if method != "GET":
            violations.append("%s إلى %s" % (method, url_host))
        elif url_host.lower() != host:
            violations.append("طلب لطرف ثالث %s" % url_host)
        elif _is_number(sent) and sent > 0:
            violations.append("جسم مرسل %s بايت" % sent)
    if violations:
        return {"ok": False, "verified_local": False,
                "violations": violations,
                "detail": "ادعاء بلا رفع كاذب: %s"
                % "؛ ".join(violations)}
    return {"ok": True, "verified_local": True, "violations": [],
            "detail": "رصد نظيف: GET لمضيف الصفحة فقط بلا جسم"}


def official_domain_gate(url, official_domains):
    """نطاق رسمي واحد ضد الانتحال — الشبيه/المختلف رفض مغلق.

    يقبل المضيف الرسمي نفسه أو نطاقه الفرعي فقط، https فقط،
    بلا بيانات دخول في الرابط وبلا punycode. jellykit.ai
    مقابل الرسمي jellykit.site = انتحال محتمل يُرفض ولو
    ادّعى أنه الأصلي. قائمة رسمية فارغة = رفض مغلق.
    """
    officials = [d.strip().lower() for d in official_domains or []
                 if isinstance(d, str) and d.strip()]
    if not officials or not isinstance(url, str):
        return {"ok": False, "detail": "لا نطاق رسمي معلن — رفض"}
    parsed = urllib.parse.urlparse(url.strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host or \
            parsed.username or parsed.password or \
            "xn--" in host:
        return {"ok": False, "host": host or None,
                "detail": "رابط غير آمن الشكل — رفض مغلق"}
    for official in officials:
        if host == official or host.endswith("." + official):
            return {"ok": True, "host": host,
                    "official": official,
                    "detail": "النطاق الرسمي نفسه"}
    return {"ok": False, "host": host,
            "detail": "%s ليس النطاق الرسمي %s — شبيه/مختلف "
                      "يُرفض ولو ادّعى الأصالة"
            % (host, "، ".join(officials))}


def free_first_gate(free_tried, measured_minutes_saved=None,
                    monthly_price=None, approved_amount=None,
                    value_per_hour=None):
    """جرّب المجاني أولًا؛ الترقية لمدفوع بتوفير مقاس وبوابة مبلغ.

    لا ترقية بلا تجربة مجانية فعلية وتوفير وقت مقاس بالأرقام
    (دقائق/شهر) يتجاوز سعره بقيمة ساعة معلنة، وموافقة مبلغ
    صريحة تساوي السعر أو تزيد (approved_amount رقم لا
    «اعمل الأحسن»). أي نقص = بقاء على المجاني، رفض مغلق.
    """
    if free_tried is not True:
        return {"ok": False, "upgrade": False,
                "detail": "لم يُجرَّب المجاني أولًا — لا ترقية"}
    if not _is_number(measured_minutes_saved) or \
            measured_minutes_saved <= 0:
        return {"ok": False, "upgrade": False,
                "detail": "توفير غير مقاس بالأرقام — لا ترقية"}
    if not _is_number(monthly_price) or monthly_price <= 0 or \
            not _is_number(value_per_hour) or value_per_hour <= 0:
        return {"ok": False, "upgrade": False,
                "detail": "سعر/قيمة ساعة غير معلنة — لا حساب"}
    monthly_value = measured_minutes_saved / 60.0 * value_per_hour
    if monthly_value <= monthly_price:
        return {"ok": False, "upgrade": False,
                "monthly_value": round(monthly_value, 2),
                "detail": "التوفير المقاس %.2f لا يغطي السعر "
                          "%.2f — ابقَ مجانيًا"
                % (monthly_value, monthly_price)}
    if not _is_number(approved_amount) or \
            approved_amount < monthly_price:
        return {"ok": False, "upgrade": False,
                "monthly_value": round(monthly_value, 2),
                "detail": "بوابة مبلغ: لا موافقة صريحة على "
                          "%.2f" % monthly_price}
    return {"ok": True, "upgrade": True,
            "monthly_value": round(monthly_value, 2),
            "detail": "توفير مقاس يغطي السعر ومبلغ معتمد"}


# تراخيص مقبولة للاعتماد التجاري عندنا؛ غيرها أو المجهول رفض.
_ALLOWED_LICENSES = frozenset({
    "MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause",
    "LGPL-2.1", "LGPL-3.0", "CC0-1.0", "MPL-2.0",
})


def surface_license_gate(surfaces, version, license_id,
                         commercial_allowed):
    """فصل سطح الاستخدام عن السعر وفحص إصدار وترخيص مغلق.

    surfaces: {"chat": "free", "api": "paid"} — «مجاني» بلا
    تسمية سطح مرفوض (محادثة مجانية لا تعني API مجانيًا).
    الإصدار المحدد وترخيصه هما الحكم لا اسم العائلة (Wan
    2.2 مفتوح والأحدث مستضاف): إصدار/ترخيص مجهول أو ترخيص
    خارج المقبول أو تجاري غير مصرّح = رفض مغلق.
    """
    if not isinstance(surfaces, dict) or not surfaces or \
            any(v not in ("free", "paid", "quota")
                for v in surfaces.values()):
        return {"ok": False,
                "detail": "أسطح/أسعار غير مسماة — «مجاني» بلا "
                          "سطح مرفوض"}
    if not isinstance(version, str) or not version.strip():
        return {"ok": False,
                "detail": "إصدار غير محدد — اسم العائلة لا يكفي"}
    if license_id not in _ALLOWED_LICENSES:
        return {"ok": False,
                "detail": "ترخيص %s مجهول/غير مقبول — رفض مغلق"
                % (license_id or "؟")}
    if commercial_allowed is not True:
        return {"ok": False,
                "detail": "استخدام تجاري غير مصرّح لهذا الإصدار"}
    return {"ok": True, "surfaces": dict(surfaces),
            "version": version.strip(), "license": license_id,
            "detail": "سطح مسمّى وإصدار وترخيص متحققان"}


def project_vitality_gate(archived, read_only, last_activity_days,
                          owner=None, owner_changed=False,
                          max_stale_days=365):
    """حيوية المشروع وملكيته قبل الاعتماد — المجهول رفض مغلق.

    مؤرشف أو للقراءة فقط (Continue بعد الاستحواذ) = رفض.
    آخر نشاط مجهول أو أقدم من الحد = رفض. مالك غير مسمّى =
    رفض؛ تغيّر الملكية مع نشاط حديث يُسجَّل تحذيرًا لا رفضًا.
    """
    if archived is True or read_only is True:
        return {"ok": False,
                "detail": "مشروع مؤرشف/للقراءة فقط — لا اعتماد "
                          "جديد"}
    if not isinstance(owner, str) or not owner.strip():
        return {"ok": False, "detail": "مالك غير مسمّى — رفض"}
    if not _is_number(last_activity_days) or \
            last_activity_days < 0:
        return {"ok": False,
                "detail": "آخر نشاط مجهول — رفض مغلق"}
    if last_activity_days > max_stale_days:
        return {"ok": False,
                "detail": "آخر نشاط قبل %s يومًا فوق حد %s — "
                          "مشروع خامل" % (last_activity_days,
                                           max_stale_days)}
    return {"ok": True, "owner": owner.strip(),
            "owner_changed": owner_changed is True,
            "detail": "حيّ ومالكه مسمّى" +
            (" (تغيّرت الملكية — راقب الصيانة)"
             if owner_changed is True else "")}


# حقول جدول الحدود الصريح الواجبة لكل خيار في أي مقارنة؛
# خيار ناقص حقلًا يُستبعد لا يُخمَّن له.
_COMPARE_FIELDS = ("name", "price_monthly", "limits",
                   "privacy_cost", "local", "watermark",
                   "account_required")


def compare_options(options):
    """مقارنة بجدول حدود صريح وثمن خصوصية بندًا لكل خيار.

    كل خيار بلا حدود معلنة أو بلا ثمن خصوصية صريح (أين
    تُخزن البيانات ومن يراها) يُستبعد برفض مغلق. قاعدة
    القرار: المحلي هو المجاني الحقيقي فيتصدر الترتيب، ثم
    الأرخص؛ وثمن الخصوصية يظهر سطرًا في كل خيار مقبول.
    """
    accepted, rejected = [], []
    for opt in options or []:
        if not isinstance(opt, dict) or \
                any(opt.get(f) is None or
                    (isinstance(opt.get(f), str) and
                     not opt[f].strip())
                    for f in _COMPARE_FIELDS) or \
                not _is_number(opt.get("price_monthly")) or \
                opt["price_monthly"] < 0 or \
                type(opt.get("local")) is not bool:
            rejected.append(
                (opt or {}).get("name") or "خيار بلا اسم")
            continue
        accepted.append({
            "name": opt["name"],
            "price_monthly": opt["price_monthly"],
            "limits": opt["limits"],
            "privacy_cost": opt["privacy_cost"],
            "local": opt["local"],
            "watermark": opt["watermark"],
            "account_required": opt["account_required"],
            "true_free": opt["local"] is True and
            opt["price_monthly"] == 0,
        })
    accepted.sort(key=lambda o: (not o["true_free"],
                                 o["price_monthly"]))
    return {"ok": bool(accepted), "options": accepted,
            "rejected": rejected,
            "decision_rule": "المحلي هو المجاني الحقيقي أولًا، "
                             "وثمن الخصوصية بند صريح لا هامش"}


def languagetool_candidate(measured_need=False):
    """LanguageTool مرشح عند حاجة مثبتة فقط — لا تثبيت الآن.

    تدقيق لغوي عربي للكتب/الروايات: نواة LGPL قابلة
    للاستضافة الذاتية، والمجاني على الويب بحد 2000 حرف
    والإضافة Premium. الاعتماد مشروط بحاجة مقاسة على نص
    حقيقي وفحص ساكن وترخيص — قبلها يبقى مرشحًا موثقًا.
    """
    if measured_need is not True:
        return {"ok": False, "candidate": True,
                "installed": False,
                "detail": "مرشح موثق فقط — لا حاجة مقاسة بعد، "
                          "لا تثبيت"}
    return {"ok": True, "candidate": True, "installed": False,
            "detail": "حاجة مقاسة: فحص ساكن وترخيص LGPL وقياس "
                      "على نص حقيقي قبل أي اعتماد ذاتي "
                      "الاستضافة"}
