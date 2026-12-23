#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات الجلب العام (lib.fetch_public) — جولة الأنماط (W1).

زوج موجب/سالب لكل سلوك: فحص robots.txt قبل الجلب، ورفض
المضيف خارج قائمة السماح، وإعادة المحاولة عند 429 بحد 3
محاولات، ولا إعادة عند 404. بلا أي شبكة حية — الجلب
وجلب robots.txt محاكاة.
"""
import os
import socket
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import fetch_public as fp
from lib import retry_policy as rp

ALLOW = ("example.com", "example.org")
URL = "https://example.com/page"
ROBOTS_ALLOW = "User-agent: *\nAllow: /\n"
ROBOTS_DISALLOW = "User-agent: *\nDisallow: /page\n"


def _robots(text):
    def fetch(robots_url, headers, timeout):
        return text
    return fetch


def _fetcher(results):
    """results: قائمة (status, headers, body) أو استثناءات."""
    calls = []

    def fetch(url, headers, timeout):
        calls.append(url)
        item = results[min(len(calls) - 1, len(results) - 1)]
        if isinstance(item, Exception):
            raise item
        return item

    fetch.calls = calls
    return fetch


class TestAllowlist(unittest.TestCase):
    def test_allowed_host_fetched(self):
        fetch = _fetcher([(200, {}, b"hello")])
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={})
        self.assertEqual(res["status"], 200)
        self.assertEqual(res["body"], b"hello")
        self.assertEqual(fetch.calls, [URL])

    def test_host_outside_allowlist_refused_without_fetch(self):
        fetch = _fetcher([(200, {}, b"hello")])
        with self.assertRaises(fp.AllowlistBlockedError):
            fp.fetch_public("https://evil.example/x",
                            allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [])

    def test_empty_allowlist_refuses_everything(self):
        fetch = _fetcher([(200, {}, b"hello")])
        with self.assertRaises(fp.AllowlistBlockedError):
            fp.fetch_public(URL, allowlist=(),
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [])

    def test_invalid_url_refused(self):
        with self.assertRaises(fp.FetchBlockedError):
            fp.fetch_public("notaurl", allowlist=ALLOW,
                            robots_cache={})


class TestRobots(unittest.TestCase):
    def test_disallowed_path_refused_and_logged(self):
        fetch = _fetcher([(200, {}, b"hello")])
        seen = []
        with self.assertRaises(fp.RobotsBlockedError) as ctx:
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_DISALLOW),
                            fetcher=fetch, robots_cache={},
                            logger=seen.append)
        self.assertIn("robots.txt", str(ctx.exception))
        self.assertEqual(fetch.calls, [])
        self.assertTrue(any("robots.txt" in m for m in seen))

    def test_allowed_path_fetched(self):
        fetch = _fetcher([(200, {}, b"ok")])
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={})
        self.assertEqual(res["body"], b"ok")

    def test_missing_robots_txt_is_fail_open(self):
        fetch = _fetcher([(200, {}, b"ok")])

        def no_robots(url, headers, timeout):
            return None  # 404 أو تعذّر — ليس منعًا

        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=no_robots,
                              fetcher=fetch, robots_cache={})
        self.assertEqual(res["body"], b"ok")

    def test_robots_fetched_once_per_host(self):
        fetch = _fetcher([(200, {}, b"ok")])
        robots_calls = []

        def robots(url, headers, timeout):
            robots_calls.append(url)
            return ROBOTS_ALLOW

        cache = {}
        for _ in range(2):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=robots,
                            fetcher=fetch, robots_cache=cache)
        self.assertEqual(len(robots_calls), 1)


class TestRetry(unittest.TestCase):
    def test_retry_on_429_then_success(self):
        fetch = _fetcher([rp.HttpStatusError(429, {}, "slow"),
                          (200, {}, b"ok")])
        policy = rp.RetryPolicy(max_attempts=3, base_delay=0.0,
                                jitter=False)
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={},
                              policy=policy)
        self.assertEqual(res["body"], b"ok")
        self.assertEqual(len(fetch.calls), 2)

    def test_429_exhausts_three_attempts(self):
        fetch = _fetcher([rp.HttpStatusError(429, {}, "slow")])
        policy = rp.RetryPolicy(max_attempts=3, base_delay=0.0,
                                jitter=False)
        with self.assertRaises(rp.HttpStatusError) as ctx:
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={},
                            policy=policy)
        self.assertEqual(ctx.exception.status, 429)
        self.assertEqual(len(fetch.calls), 3)

    def test_no_retry_on_404(self):
        fetch = _fetcher([rp.HttpStatusError(404, {}, "gone")])
        policy = rp.RetryPolicy(max_attempts=3, base_delay=0.0,
                                jitter=False)
        with self.assertRaises(rp.HttpStatusError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={},
                            policy=policy)
        self.assertEqual(len(fetch.calls), 1)

    def test_retry_after_too_long_propagates(self):
        fetch = _fetcher([rp.HttpStatusError(
            429, {"Retry-After": "300"}, "slow")])
        policy = rp.RetryPolicy(max_attempts=3, base_delay=0.0,
                                jitter=False)
        with self.assertRaises(rp.RetryAfterTooLong):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={},
                            policy=policy)
        self.assertEqual(len(fetch.calls), 1)

    def test_transport_retried(self):
        fetch = _fetcher([rp.TransportError("قطع"),
                          (200, {}, b"ok")])
        policy = rp.RetryPolicy(max_attempts=3, base_delay=0.0,
                                jitter=False)
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={},
                              policy=policy)
        self.assertEqual(res["body"], b"ok")
        self.assertEqual(len(fetch.calls), 2)


class TestSsrfGuard(unittest.TestCase):
    """حارس SSRF (نمط obscura الآمن): لا شبكة داخلية أبدًا."""

    def test_private_literal_refused_even_if_allowlisted(self):
        fetch = _fetcher([(200, {}, b"ok")])
        for url, host in (("http://127.0.0.1/admin", "127.0.0.1"),
                          ("http://10.0.0.5/", "10.0.0.5"),
                          ("http://192.168.1.1/", "192.168.1.1"),
                          ("http://[::1]/", "::1"),
                          ("http://169.254.169.254/latest", "169.254.169.254")):
            with self.assertRaises(fp.PrivateNetworkBlockedError):
                fp.fetch_public(url, allowlist=(host,),
                                robots_fetcher=_robots(ROBOTS_ALLOW),
                                fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [])

    def test_localhost_and_credentials_refused(self):
        fetch = _fetcher([(200, {}, b"ok")])
        with self.assertRaises(fp.PrivateNetworkBlockedError):
            fp.fetch_public("http://localhost:9222/json",
                            allowlist=("localhost",),
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        with self.assertRaises(fp.FetchBlockedError):
            fp.fetch_public("https://user:pass@example.com/page",
                            allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [])

    def test_dns_resolving_private_refused(self):
        fetch = _fetcher([(200, {}, b"ok")])
        with self.assertRaises(fp.PrivateNetworkBlockedError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={},
                            resolver=lambda h: ["93.184.216.34",
                                                "10.1.2.3"])
        self.assertEqual(fetch.calls, [])

    def test_alternate_private_forms_refused(self):
        # عيب مؤجل 3: أشكال inet_aton البديلة كانت تمرّ أسماء DNS.
        fetch = _fetcher([(200, {}, b"ok")])
        for host in ("0x7f000001", "2130706433", "0177.0.0.1",
                     "127.1", "127.0.0.1.", "localhost.", "0",
                     "0x7f.1", "3232235521", "2852039166",
                     "0xa9fea9fe", "100.64.0.1", "224.0.0.1",
                     "256.0.0.1", "08.0.0.1", "printer.local",
                     "metadata.google.internal",
                     "::ffff:127.0.0.1", "0.0.0.0", "::",
                     "fc00::1", "fe80::1", "64:ff9b::a9fe:a9fe",
                     "::ffff:0:127.0.0.1"):
            with self.assertRaises(fp.PrivateNetworkBlockedError,
                                   msg=host):
                fp.assert_public_host(host)
            url = ("http://[%s]/" % host if ":" in host
                   else "http://%s/" % host)
            with self.assertRaises(fp.PrivateNetworkBlockedError,
                                   msg=url):
                fp.fetch_public(url, allowlist=(host,),
                                robots_fetcher=_robots(ROBOTS_ALLOW),
                                fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [])

    def test_alternate_public_forms_allowed(self):
        fp.assert_public_host("8.8.8.8")
        fp.assert_public_host("0x08080808")
        fp.assert_public_host("example.com",
                              resolver=lambda h: ["8.8.8.8"])

    def test_dns_alternate_private_forms_refused(self):
        for addrs in (["8.8.8.8", "0x7f000001"], ["2130706433"],
                      ["::ffff:10.0.0.1"], ["64:ff9b::a9fe:a9fe"]):
            with self.assertRaises(fp.PrivateNetworkBlockedError):
                fp.assert_public_host(
                    "example.com", resolver=lambda h, a=addrs: a)

    def test_dns_public_and_resolution_failure(self):
        fetch = _fetcher([(200, {}, b"ok")])
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={},
                              resolver=lambda h: ["93.184.216.34"])
        self.assertEqual(res["body"], b"ok")

        def boom(host):
            raise OSError("no dns")

        with self.assertRaises(fp.PrivateNetworkBlockedError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={},
                            resolver=boom)


def _url_fetcher(routes):
    """routes: {url: (status, headers, body)}؛ يسجل كل طلب."""
    calls = []

    def fetch(url, headers, timeout):
        calls.append(url)
        return routes[url]

    fetch.calls = calls
    return fetch


class TestRedirectGuard(unittest.TestCase):
    """إعادة التوجيه لا تتجاوز SSRF/السماح (إصلاح 2026-12-21)."""

    def test_redirect_to_private_literal_blocked_unfetched(self):
        fetch = _url_fetcher({URL: (302, {"Location":
                                          "http://127.0.0.1/admin"},
                                    b"")})
        with self.assertRaises(fp.PrivateNetworkBlockedError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [URL])

    def test_redirect_outside_allowlist_blocked_unfetched(self):
        fetch = _url_fetcher({URL: (302, {"Location":
                                          "https://evil.example/x"},
                                    b"")})
        with self.assertRaises(fp.AllowlistBlockedError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        self.assertEqual(fetch.calls, [URL])

    def test_redirect_dns_private_blocked_unfetched(self):
        fetch = _url_fetcher({URL: (302, {"Location":
                                          "https://example.org/x"},
                                    b"")})

        def resolver(host):
            return (["93.184.216.34"] if host == "example.com"
                    else ["10.0.0.9"])

        with self.assertRaises(fp.PrivateNetworkBlockedError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={},
                            resolver=resolver)
        self.assertEqual(fetch.calls, [URL])

    def test_redirect_credentials_and_scheme_blocked(self):
        for target in ("https://user:pass@example.org/x",
                       "ftp://example.org/x",
                       "file:///etc/passwd"):
            fetch = _url_fetcher({URL: (302, {"Location": target},
                                        b"")})
            with self.assertRaises(fp.FetchBlockedError):
                fp.fetch_public(URL, allowlist=ALLOW,
                                robots_fetcher=_robots(ROBOTS_ALLOW),
                                fetcher=fetch, robots_cache={})
            self.assertEqual(fetch.calls, [URL])

    def test_redirect_to_allowlisted_host_followed(self):
        fetch = _url_fetcher({
            URL: (301, {"Location": "https://example.org/final"},
                  b""),
            "https://example.org/final": (200, {}, b"done"),
        })
        robots_hosts = []

        def robots(robots_url, headers, timeout):
            robots_hosts.append(robots_url)
            return ROBOTS_ALLOW

        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=robots,
                              fetcher=fetch, robots_cache={})
        self.assertEqual(res["body"], b"done")
        self.assertEqual(res["url"], "https://example.org/final")
        self.assertEqual(fetch.calls,
                         [URL, "https://example.org/final"])
        # robots.txt فُحص لمضيف القفزة أيضًا قبل جلبها.
        self.assertIn("https://example.org/robots.txt", robots_hosts)

    def test_relative_redirect_same_host_followed(self):
        fetch = _url_fetcher({
            URL: (302, {"location": "/other"}, b""),
            "https://example.com/other": (200, {}, b"ok"),
        })
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={})
        self.assertEqual(res["body"], b"ok")
        self.assertEqual(res["url"], "https://example.com/other")

    def test_redirect_loop_hits_cap(self):
        calls = []

        def fetch(url, headers, timeout):
            calls.append(url)
            return (302, {"Location": "/loop"}, b"")

        with self.assertRaises(fp.FetchBlockedError):
            fp.fetch_public(URL, allowlist=ALLOW,
                            robots_fetcher=_robots(ROBOTS_ALLOW),
                            fetcher=fetch, robots_cache={})
        self.assertEqual(len(calls), fp.MAX_REDIRECTS + 1)

    def test_redirect_without_location_returned_as_is(self):
        fetch = _url_fetcher({URL: (302, {}, b"")})
        res = fp.fetch_public(URL, allowlist=ALLOW,
                              robots_fetcher=_robots(ROBOTS_ALLOW),
                              fetcher=fetch, robots_cache={})
        self.assertEqual(res["status"], 302)
        self.assertEqual(fetch.calls, [URL])

    def test_robots_redirect_to_private_not_followed(self):
        calls = []

        def fake_default(url, headers, timeout):
            calls.append(url)
            return (302, {"Location": "http://127.0.0.1/robots.txt"},
                    b"")

        with mock.patch.object(fp, "_default_fetcher", fake_default):
            rules = fp._default_robots_fetcher(
                "https://example.com/robots.txt", {}, 5,
                allowed={"example.com"}, resolver=None)
        self.assertIsNone(rules)
        self.assertEqual(calls, ["https://example.com/robots.txt"])

    def test_robots_redirect_allowlisted_followed(self):
        routes = {
            "https://example.com/robots.txt":
                (302, {"Location": "https://example.org/robots.txt"},
                 b""),
            "https://example.org/robots.txt":
                (200, {}, b"User-agent: *\nDisallow: /x\n"),
        }
        with mock.patch.object(
                fp, "_default_fetcher",
                lambda url, headers, timeout: routes[url]):
            rules = fp._default_robots_fetcher(
                "https://example.com/robots.txt", {}, 5,
                allowed={"example.com", "example.org"},
                resolver=None)
        self.assertIn("Disallow: /x", rules)


class TestRedirectLocalServer(unittest.TestCase):
    """مسار الشبكة الحقيقي (urllib) ضد خادم محلي: قفزة لخاص تُحجب."""

    def test_default_fetcher_redirect_to_loopback_blocked(self):
        hits = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                hits.append(self.path)
                if self.path == "/start":
                    self.send_response(302)
                    self.send_header(
                        "Location",
                        "http://127.0.0.1:%d/secret" % port)
                    self.end_headers()
                elif self.path == "/secret":
                    body = b"INTERNAL"
                    self.send_response(200)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                else:
                    self.send_response(404)
                    self.end_headers()

        server = HTTPServer(("127.0.0.1", 0), Handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever,
                                  daemon=True)
        thread.start()
        self.addCleanup(server.shutdown)
        real_gai = socket.getaddrinfo

        def fake_gai(host, port_, *args, **kwargs):
            if host == "public.example":
                return [(socket.AF_INET, socket.SOCK_STREAM, 6, "",
                         ("127.0.0.1", port_))]
            return real_gai(host, port_, *args, **kwargs)

        env = {"no_proxy": "public.example,127.0.0.1",
               "NO_PROXY": "public.example,127.0.0.1"}
        with mock.patch.dict(os.environ, env), \
                mock.patch.object(socket, "getaddrinfo", fake_gai):
            with self.assertRaises(fp.PrivateNetworkBlockedError):
                fp.fetch_public(
                    "http://public.example:%d/start" % port,
                    allowlist=("public.example",),
                    resolver=lambda host: ["93.184.216.34"],
                    robots_fetcher=_robots(ROBOTS_ALLOW),
                    robots_cache={})
        # إغلاق TOCTOU (23 ديسمبر 2026): الحلّ الثاني المسموم
        # (loopback) يُرفض قبل أي اتصال — لا /start أصلًا.
        self.assertEqual(hits, [])


class TestJellyKitPaidVsFree(unittest.TestCase):
    """أنماط JellyKit/مدفوع-مقابل-مجاني (23 ديسمبر 2026)."""

    def test_processing_route_local_first_fail_closed(self):
        self.assertEqual(fp.processing_route(
            "sensitive", True)["route"], "local")
        self.assertFalse(fp.processing_route(
            "sensitive", False)["ok"])
        self.assertFalse(fp.processing_route(
            "internal", False)["ok"])
        self.assertFalse(fp.processing_route("؟؟", False)["ok"])
        self.assertEqual(fp.processing_route(
            "public", True)["route"], "local")
        self.assertEqual(fp.processing_route(
            "public", False)["route"], "external_conditional")

    def test_no_upload_claim_verified_not_trusted(self):
        clean = [{"method": "GET",
                  "url": "https://jellykit.site/app.js",
                  "bytes_sent": 0}]
        self.assertTrue(fp.verify_no_upload_claim(
            clean, "jellykit.site")["verified_local"])
        upload = clean + [{"method": "POST",
                           "url": "https://jellykit.site/up",
                           "bytes_sent": 999}]
        self.assertFalse(fp.verify_no_upload_claim(
            upload, "jellykit.site")["ok"])
        tracker = clean + [{"method": "GET",
                            "url": "https://tracker.example/p",
                            "bytes_sent": 0}]
        self.assertFalse(fp.verify_no_upload_claim(
            tracker, "jellykit.site")["ok"])
        self.assertFalse(fp.verify_no_upload_claim(
            [], "jellykit.site")["ok"])
        self.assertFalse(fp.verify_no_upload_claim(
            None, "jellykit.site")["ok"])

    def test_official_domain_gate_rejects_lookalike(self):
        official = ["jellykit.site"]
        self.assertTrue(fp.official_domain_gate(
            "https://jellykit.site/tools", official)["ok"])
        self.assertTrue(fp.official_domain_gate(
            "https://www.jellykit.site/", official)["ok"])
        for url in ("https://jellykit.ai/", "https://jellykit.net/",
                    "https://jellykit.site.evil.com/",
                    "http://jellykit.site/",
                    "https://user:pw@jellykit.site/"):
            self.assertFalse(fp.official_domain_gate(
                url, official)["ok"], url)
        self.assertFalse(fp.official_domain_gate(
            "https://jellykit.site/", [])["ok"])

    def test_free_first_upgrade_needs_measured_saving_and_amount(self):
        base = dict(free_tried=True, measured_minutes_saved=600,
                    monthly_price=20, approved_amount=20,
                    value_per_hour=10)
        self.assertTrue(fp.free_first_gate(**base)["upgrade"])
        for change in ({"free_tried": False},
                       {"measured_minutes_saved": None},
                       {"measured_minutes_saved": 0},
                       {"measured_minutes_saved": 30},
                       {"approved_amount": None},
                       {"approved_amount": 5}):
            args = dict(base, **change)
            self.assertFalse(
                fp.free_first_gate(**args)["upgrade"], change)

    def test_surface_and_license_gate_fail_closed(self):
        ok = fp.surface_license_gate(
            {"chat": "free", "api": "paid"}, "2.2",
            "Apache-2.0", True)
        self.assertTrue(ok["ok"], ok)
        self.assertFalse(fp.surface_license_gate(
            {}, "2.2", "Apache-2.0", True)["ok"])
        self.assertFalse(fp.surface_license_gate(
            {"chat": "free"}, "", "Apache-2.0", True)["ok"])
        self.assertFalse(fp.surface_license_gate(
            {"chat": "free"}, "3.0", "proprietary", True)["ok"])
        self.assertFalse(fp.surface_license_gate(
            {"chat": "free"}, "2.2", "Apache-2.0", False)["ok"])
        self.assertFalse(fp.surface_license_gate(
            {"chat": "free"}, "2.2", None, True)["ok"])

    def test_project_vitality_gate(self):
        self.assertTrue(fp.project_vitality_gate(
            False, False, 30, owner="Vane")["ok"])
        self.assertFalse(fp.project_vitality_gate(
            True, False, 30, owner="Continue")["ok"])
        self.assertFalse(fp.project_vitality_gate(
            False, True, 30, owner="Continue")["ok"])
        self.assertFalse(fp.project_vitality_gate(
            False, False, None, owner="X")["ok"])
        self.assertFalse(fp.project_vitality_gate(
            False, False, 900, owner="X")["ok"])
        self.assertFalse(fp.project_vitality_gate(
            False, False, 30, owner=None)["ok"])
        changed = fp.project_vitality_gate(
            False, False, 30, owner="Cursor", owner_changed=True)
        self.assertTrue(changed["ok"])
        self.assertTrue(changed["owner_changed"])

    def test_compare_options_privacy_and_limits_explicit(self):
        local = {"name": "Whisper محلي", "price_monthly": 0,
                 "limits": "بلا حد، CPU", "privacy_cost":
                 "لا يغادر الجهاز", "local": True,
                 "watermark": "لا", "account_required": "لا"}
        cloud = {"name": "خدمة سحابية", "price_monthly": 0,
                 "limits": "2000 حرف", "privacy_cost":
                 "نص يُخزن عند المزود", "local": False,
                 "watermark": "لا", "account_required": "نعم"}
        incomplete = {"name": "مجاني مجهول", "price_monthly": 0}
        result = fp.compare_options([cloud, incomplete, local])
        self.assertTrue(result["ok"])
        self.assertEqual(result["rejected"], ["مجاني مجهول"])
        self.assertEqual(result["options"][0]["name"],
                         "Whisper محلي")
        self.assertIs(result["options"][0]["true_free"], True)
        for opt in result["options"]:
            self.assertTrue(opt["privacy_cost"])
            self.assertTrue(opt["limits"])
        self.assertFalse(fp.compare_options([])["ok"])

    def test_languagetool_candidate_not_installed(self):
        result = fp.languagetool_candidate()
        self.assertTrue(result["candidate"])
        self.assertFalse(result["installed"])
        self.assertFalse(result["ok"])
        measured = fp.languagetool_candidate(measured_need=True)
        self.assertTrue(measured["ok"])
        self.assertFalse(measured["installed"])


if __name__ == "__main__":
    unittest.main()
