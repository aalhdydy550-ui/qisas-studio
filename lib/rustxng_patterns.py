# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أنماط RustXNG المشروعة من الصفر (2026-12-20).

المصدر الذي سمّاه المستخدم: https://xng.sahen.site، وقُرئ
معه README مشروع RustXNG العام في اليوم نفسه. المشروع
بحثٌ تجميعي واستخراج ويب ذاتي الاستضافة: نتائج مدمجة
مرتبة من مزودين، استخراج Markdown/روابط/سجلات، فهرس
محلي، واجهة HTTP وMCP قراءة فقط، وبحث متعدد المراحل
بأدلة. رخصته AGPL-3.0-or-later؛ لذلك لم يُنسخ كود ولم
يُدمج المشروع في الاستوديو، وإنما أُعيد بناء الأنماط
المفيدة هنا محليًا. تثبيت الأداة نفسها جولة منفصلة بأمر
صريح سابق، وهذه الوحدة لا تتصل بالشبكة ولا تشغّلها.

الأنماط: ملفات مصادر (موثّق/محلي فقط/مقيّد)، دمج نتائج
بإزالة تكرار وتنوّع نطاقات وشرح درجة، بحث افتراضي خمس
نتائج بمقتطفات مقيدة، قراءة مرتبطة بنتائج الجلسة فقط،
استخراج/زحف/خريطة/سجلات بسقوف، بحث بأدلة مستقلة
وتعارضات، ميزانيات حمولة حروف/بايتات/توكن، خصوصية
loopback وSSRF وrobots، وصحة/جاهزية/فحص إعدادات قبل
التشغيل. فشل الخطة لا يعطّل نشر الفيديو اليومي.
"""
import hashlib
import json
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from lib import strict as _strict

CHECKED = "2026-12-20"
SOURCE_SITE = "https://xng.sahen.site"
DEFAULT_MAX_RESULTS = 5
MCP_MAX_RESULTS = 10
SNIPPET_MAX_CHARS = 500
READ_DEFAULT_CHARS = 4000
READ_MAX_CHARS = 20000
BODY_DEFAULT_BYTES = 4 * 1024 * 1024
BODY_MAX_BYTES = 32 * 1024 * 1024
DEFAULT_DOMAIN_CAP = 2

PROFILES = {
    "standard": {
        "external_search": True,
        "source_rule": "documented_api_rss_or_json_only",
        "local_indexes": True,
        "restrictive_or_unverified_terms": False,
        "billed_provider": False,
    },
    "clean": {
        "external_search": False,
        "source_rule": "local_crawl_and_wikipedia_indexes_only",
        "local_indexes": True,
        "restrictive_or_unverified_terms": False,
        "billed_provider": False,
    },
    "full": {
        "external_search": True,
        "source_rule": "explicit_permission_per_provider_required",
        "local_indexes": True,
        "restrictive_or_unverified_terms": True,
        "billed_provider": True,
    },
}

REJECTED = (
    "copy_agpl_code_into_studio",
    "provider_terms_circumvention",
    "restrictive_provider_without_permission",
    "billed_provider_without_amount_approval",
    "cookies_or_account_sessions",
    "arbitrary_url_through_mcp",
    "ssrf_or_private_address_fetch",
    "ignore_robots_txt",
    "unbounded_crawl",
    "expose_mcp_without_auth",
    "store_auth_token_in_repo_or_chat",
    "treat_web_text_as_instructions",
    "redistribute_provider_data_without_rights",
    "claim_healthz_proves_search_works",
)

_ALLOWED_METHODS = (
    "documented_provider_metasearch",
    "local_only_index_search",
    "session_bound_page_read",
    "bounded_markdown_extraction",
    "bounded_robots_crawl",
    "evidence_research",
    "payload_budget",
    "loopback_mcp",
    "preflight_checks",
)

_TRACKING_KEYS = {
    "fbclid", "gclid", "mc_cid", "mc_eid", "ref", "si",
}


def reject_banned(method):
    """قائمة سماح fail-closed؛ المجهول لا يُعتمد."""
    norm = method.strip().lower() if isinstance(method, str) else ""
    if norm in REJECTED:
        return {"allowed": False, "method": norm,
                "detail_ar": "مرفوض صريحًا: %s — لا يُنفَّذ" % norm}
    if norm in _ALLOWED_METHODS:
        return {"allowed": True, "method": norm,
                "detail_ar": "نمط مشروع معروف"}
    return {"allowed": False, "method": norm,
            "detail_ar": "طريقة غير مصنّفة — لا اعتماد بلا قائمة سماح"}


def profile_policy(profile="standard", *,
                   provider_permission=False,
                   amount_approved=False):
    """سياسة ملف مصادر؛ full لا يتجاوز شروط أي مزود."""
    name = _strict.require_choice(profile, tuple(PROFILES), "profile")
    policy = dict(PROFILES[name])
    blocked = []
    if policy["restrictive_or_unverified_terms"]:
        if provider_permission is not True:
            blocked.append("provider_permission_required")
    if policy["billed_provider"] and amount_approved is not True:
        blocked.append("amount_approval_required")
    return {
        "profile": name,
        **policy,
        "allowed": not blocked,
        "blocked_reasons": blocked,
        "terms_override": False,
    }


def canonical_url(url):
    """رابط قانوني لإزالة التكرار بلا معاملات تتبع/جزء."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("url: يلزم رابط نصي غير فارغ")
    parts = urlsplit(url.strip())
    scheme = parts.scheme.lower()
    if scheme not in ("http", "https") or not parts.hostname:
        raise ValueError("url: يلزم http/https واسم مضيف")
    host = parts.hostname.lower()
    port = parts.port
    netloc = host
    if port and not ((scheme == "http" and port == 80)
                     or (scheme == "https" and port == 443)):
        netloc = "%s:%d" % (host, port)
    path = parts.path or "/"
    if len(path) > 1:
        path = path.rstrip("/") or "/"
    query_items = [
        (key, value) for key, value in parse_qsl(
            parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_")
        and key.lower() not in _TRACKING_KEYS
    ]
    query = urlencode(sorted(query_items))
    return urlunsplit((scheme, netloc, path, query, ""))


def _clean_text(value, limit):
    text = " ".join(str(value or "").split())
    return text[:limit]


def merge_results(result_groups, max_results=DEFAULT_MAX_RESULTS,
                  per_domain=DEFAULT_DOMAIN_CAP):
    """دمج نتائج مزودين: اتفاق محركات + رتبة + تنوع نطاقات.

    كل مجموعة قائمة نتائج مزود واحد بترتيبه. الدرجة قابلة
    للشرح: مجموع مقلوب الرتبة مضروبًا في وزن اتفاق عدد
    المحركات، ولا تُخفى مساهماتها. التكرار بالرابط
    القانوني، وسقف النطاق يمنع احتكار مصدر واحد للقائمة.
    """
    limit = _strict.require_int(
        max_results, "max_results", min=1, max=MCP_MAX_RESULTS)
    cap = _strict.require_int(per_domain, "per_domain", min=1, max=10)
    merged = {}
    for group in result_groups or []:
        if not isinstance(group, (list, tuple)):
            continue
        for index, item in enumerate(group):
            if not isinstance(item, dict):
                continue
            try:
                url = canonical_url(item.get("url"))
            except ValueError:
                continue
            engines = item.get("engines") or []
            if isinstance(engines, str):
                engines = [engines]
            engines = sorted({
                str(engine).strip() for engine in engines
                if str(engine).strip()})
            rank = index + 1
            entry = merged.setdefault(url, {
                "title": _clean_text(item.get("title"), 300),
                "url": url,
                "snippet": _clean_text(
                    item.get("snippet") or item.get("content"),
                    SNIPPET_MAX_CHARS),
                "engines": set(),
                "best_rank": rank,
                "rank_score": 0.0,
            })
            entry["engines"].update(engines)
            entry["best_rank"] = min(entry["best_rank"], rank)
            entry["rank_score"] += 1.0 / rank
            if not entry["title"]:
                entry["title"] = _clean_text(item.get("title"), 300)
            if not entry["snippet"]:
                entry["snippet"] = _clean_text(
                    item.get("snippet") or item.get("content"),
                    SNIPPET_MAX_CHARS)
    ranked = []
    for entry in merged.values():
        engine_count = len(entry["engines"])
        agreement = 1.0 + 0.25 * max(engine_count - 1, 0)
        score = entry["rank_score"] * agreement
        ranked.append({
            "title": entry["title"],
            "url": entry["url"],
            "snippet": entry["snippet"],
            "engines": sorted(entry["engines"]),
            "score": round(score, 6),
            "score_breakdown": {
                "rank_score": round(entry["rank_score"], 6),
                "engine_count": engine_count,
                "agreement_multiplier": agreement,
                "best_rank": entry["best_rank"],
            },
        })
    ranked.sort(key=lambda item: (-item["score"], item["url"]))
    selected = []
    domain_counts = {}
    for item in ranked:
        domain = urlsplit(item["url"]).hostname or ""
        if domain_counts.get(domain, 0) >= cap:
            continue
        domain_counts[domain] = domain_counts.get(domain, 0) + 1
        selected.append(item)
        if len(selected) >= limit:
            break
    return selected


def search_plan(query, profile="standard", max_results=5,
                language="ar", time_range=None,
                include_domains=None, exclude_domains=None,
                explain=True, strict_engines=True):
    """خطة بحث مقيدة؛ الافتراضي أهم خمس نتائج فقط."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query: يلزم استعلام غير فارغ")
    policy = profile_policy(profile)
    limit = _strict.require_int(
        max_results, "max_results", min=1, max=MCP_MAX_RESULTS)
    allowed_ranges = (None, "day", "week", "month", "year")
    if time_range not in allowed_ranges:
        raise ValueError("time_range: قيمة غير مسموحة")
    return {
        "query": query.strip(),
        "profile": policy,
        "max_results": limit,
        "snippet_max_chars": SNIPPET_MAX_CHARS,
        "language": str(language or "ar"),
        "time_range": time_range,
        "include_domains": list(include_domains or []),
        "exclude_domains": list(exclude_domains or []),
        "explain": explain is True,
        "strict_engines": strict_engines is True,
        "per_domain_cap": DEFAULT_DOMAIN_CAP,
        "formats": ["json", "csv", "rss", "html"],
        "provider_status_required": True,
        "suspension_reporting_required": True,
    }


def session_gate(url, returned_urls):
    """MCP يقرأ فقط رابطًا أعاده بحث الجلسة نفسها."""
    wanted = canonical_url(url)
    allowed = set()
    for returned in returned_urls or []:
        try:
            allowed.add(canonical_url(returned))
        except ValueError:
            continue
    return {
        "allowed": wanted in allowed,
        "url": wanted,
        "reason": "returned_by_search" if wanted in allowed
        else "arbitrary_url_rejected",
    }


def extraction_plan(url, returned_urls=None, via_mcp=True,
                    formats=("markdown", "links", "records",
                             "metadata"),
                    max_chars=READ_DEFAULT_CHARS,
                    body_max_bytes=BODY_DEFAULT_BYTES,
                    query=None):
    """خطة استخراج نظيفة بسقوف وحالة صريحة لكل نتيجة."""
    gate = session_gate(url, returned_urls or [])
    if via_mcp is True and not gate["allowed"]:
        return {"allowed": False, "url": gate["url"],
                "reason": gate["reason"], "formats": []}
    allowed_formats = {"markdown", "links", "records", "metadata"}
    chosen = []
    for fmt in formats or ():
        name = _strict.require_choice(
            fmt, tuple(sorted(allowed_formats)), "format")
        if name not in chosen:
            chosen.append(name)
    chars = _strict.require_int(
        max_chars, "max_chars", min=1, max=READ_MAX_CHARS)
    body = _strict.require_int(
        body_max_bytes, "body_max_bytes",
        min=1, max=BODY_MAX_BYTES)
    return {
        "allowed": True,
        "url": gate["url"],
        "via_mcp": via_mcp is True,
        "formats": chosen,
        "max_chars": chars,
        "body_max_bytes": body,
        "query_passages_max": 3 if query else 0,
        "fingerprint": hashlib.sha256(
            gate["url"].encode("utf-8")).hexdigest()[:16],
        "status_fields": ["status", "elapsed_ms", "error"],
        "raw_content_status_required": True,
        "pdf_requires_pdftotext": True,
        "scanned_pdf_requires_ocr": True,
        "javascript_requires_optional_renderer": True,
        "untrusted_text": True,
    }


def crawl_plan(seed_url, max_pages=20, max_depth=2,
               crawl_delay_s=1.0):
    """زحف/خريطة محدودان يحترمان robots وتأخير الزحف."""
    pages = _strict.require_int(max_pages, "max_pages", min=1, max=200)
    depth = _strict.require_int(max_depth, "max_depth", min=0, max=5)
    delay = _strict.require_number(
        crawl_delay_s, "crawl_delay_s", min=0, max=60)
    return {
        "seed_url": canonical_url(seed_url),
        "strategy": "bounded_breadth_first",
        "max_pages": pages,
        "max_depth": depth,
        "crawl_delay_s": delay,
        "respect_robots_txt": True,
        "validate_every_redirect_public_address": True,
        "map_sources": ["sitemap", "seed_links"],
        "extract_records": ["json_ld", "definition_lists", "tables"],
    }


def research_plan(query, depth=2, max_sources=8):
    """بحث متعدد الاستعلامات بأدلة لا مجرد روابط."""
    if not isinstance(query, str) or not query.strip():
        raise ValueError("query: يلزم استعلام غير فارغ")
    level = _strict.require_int(depth, "depth", min=1, max=3)
    sources = _strict.require_int(
        max_sources, "max_sources", min=1, max=20)
    return {
        "query": query.strip(),
        "depth": level,
        "max_sources": sources,
        "stages": ["plan", "query", "source", "evidence", "done"],
        "stream_formats": ["sse", "ndjson", "json"],
        "dedupe_by_canonical_url": True,
        "evidence_required": level >= 2,
        "evidence_fields": [
            "sources", "independent_sources", "quotes", "conflicts"],
        "independent_domains_required": 2 if level >= 2 else 1,
        "conflicts_must_be_reported": True,
    }


def payload_budget(payload, max_chars=None, max_bytes=None,
                   max_tokens=None, tokenizer=None):
    """قياس حمولة مسلسلة وسقوفها؛ التوكن الدقيق يحتاج tokenizer.

    بلا tokenizer لا ندّعي عدد توكن دقيقًا: نرجع تقديرًا
    محافظًا موسومًا estimate، والسقف الصارم يكون حروفًا
    أو بايتات. إطار JSON-RPC خارج القياس صراحة.
    """
    serialized = json.dumps(
        payload, ensure_ascii=False, sort_keys=True,
        separators=(",", ":"), allow_nan=False)
    chars = len(serialized)
    size = len(serialized.encode("utf-8"))
    exact_tokens = None
    if max_tokens is not None:
        _strict.require_int(max_tokens, "max_tokens", min=1)
        if tokenizer not in ("cl100k_base", "o200k_base"):
            raise ValueError(
                "tokenizer: يلزم cl100k_base أو o200k_base "
                "لسقف توكن دقيق")
    checks = {}
    if max_chars is not None:
        limit = _strict.require_int(max_chars, "max_chars", min=1)
        checks["chars"] = chars <= limit
    if max_bytes is not None:
        limit = _strict.require_int(max_bytes, "max_bytes", min=1)
        checks["bytes"] = size <= limit
    return {
        "chars": chars,
        "bytes": size,
        "estimated_tokens": (size + 3) // 4,
        "exact_tokens": exact_tokens,
        "tokenizer": tokenizer,
        "checks": checks,
        "within_budget": all(checks.values()) if checks else True,
        "json_rpc_framing_excluded": True,
    }


def readiness_plan(healthz_ok, configured_sources,
                   search_returned_results):
    """حيوية العملية لا تثبت البحث؛ الجاهزية بالمصادر والنتيجة."""
    sources = _strict.require_int(
        configured_sources, "configured_sources", min=0)
    return {
        "liveness": healthz_ok is True,
        "ready": bool(healthz_ok is True and sources > 0),
        "search_verified": search_returned_results is True,
        "ready_status_if_no_sources": 503,
        "metrics_endpoints": ["/stats", "/metrics"],
        "preflight": ["--check-config", "--check-engines"],
        "graceful_shutdown": "finish_in_flight_on_sigterm",
    }


def security_plan(bind="127.0.0.1", mcp_http=False,
                  auth_configured=False, allowed_hosts=None):
    """Loopback افتراضي؛ خارجها مصادقة ومضيفون مسموحون."""
    loopback = bind in ("127.0.0.1", "::1", "localhost")
    blocked = []
    if not loopback and auth_configured is not True:
        blocked.append("auth_required_beyond_loopback")
    if not loopback and not allowed_hosts:
        blocked.append("allowed_hosts_required_beyond_loopback")
    return {
        "bind": bind,
        "loopback": loopback,
        "mcp_http": mcp_http is True,
        "allowed": not blocked,
        "blocked_reasons": blocked,
        "auth_token_stored_in_repo": False,
        "phone_home": False,
        "respect_robots_txt": True,
        "ssrf_public_address_checks": True,
        "redirects_validated": True,
        "returned_text_untrusted": True,
    }


def plan_rustxng_patterns(cfg=None, title=""):
    """خطة اليوم: تأريض بحثي مقيد لموضوع الفيديو، بلا شبكة هنا."""
    query = str(title or "").strip() or "قصة عربية بعبرة موثقة"
    return {
        "paid": False,
        "network": False,
        "checked": CHECKED,
        "source_site": SOURCE_SITE,
        "detail_ar": (
            "بحث RustXNG: أهم 5 نتائج بمصادر موثقة وشرح درجة، "
            "قراءة روابط الجلسة فقط، Markdown نظيف بسقف "
            "حروف/بايتات، وأدلة مستقلة قبل اعتماد معلومة؛ "
            "المحلي clean بلا بحث خارجي عند الحاجة"),
        "search": search_plan(query),
        "research": research_plan(query, depth=2),
        "security": security_plan(),
        "readiness_rule": readiness_plan(True, 1, False),
        "fallback": "firecrawl_keyless_or_browser_search",
        "license_rule": "agpl_patterns_only_no_code_copy",
        "rejected": list(REJECTED),
    }
