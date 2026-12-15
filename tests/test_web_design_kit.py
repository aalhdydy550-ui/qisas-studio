#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات web-design-kit — تدقيق محلي واستخراج مرن بلا شبكة."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import web_design_kit as wk  # noqa: E402

GOOD = """<!DOCTYPE html><html lang="ar" dir="rtl"><head>
<title>قصص وعبر</title><meta name="viewport" content="width=device-width">
<style>
body { color: #1a1a1a; background-color: #ffffff; font-size: 16px;
       margin-inline-start: 8px; text-align: start; }
.btn { width: 48px; height: 48px; font-size: 16px;
       color: #ffffff; background-color: #14532d; }
@media (prefers-reduced-motion: reduce) { * { transition: none; } }
a { transition: color .2s; }
</style></head><body>
<h1>عنوان</h1><h2>فرعي</h2>
<img src="cover.jpg" alt="غلاف القصة">
<article class="story featured"><h2 class="headline">حكاية اليوم</h2>
<p class="price">السعر 25 جنيهًا</p>
<a class="btn" href="/story/1">اقرأ</a></article>
</body></html>"""

BAD = """<html lang="ar"><head></head><body>
<h1>أ</h1><h3>قفزة</h3><img src="x.png">
<p style="color:#bbbbbb;background-color:#ffffff;font-size:10px">باهت</p>
<button style="width:20px;height:20px">صغير</button>
</body></html>"""

ROBOTS = """User-agent: *
Disallow: /private/
Allow: /private/public.html
Crawl-delay: 5
"""


class TestContrast(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertEqual(wk.contrast_ratio("#000000", "#ffffff"), 21.0)
        self.assertEqual(wk.contrast_ratio("#fff", "#000"), 21.0)

    def test_known_gray_fails_aa(self):
        row = wk.check_contrast("#bbbbbb", "#ffffff")
        self.assertFalse(row["ok"])
        self.assertLess(row["ratio"], 4.5)

    def test_large_text_lower_bar(self):
        small = wk.check_contrast("#777777", "#ffffff", font_px=16)
        large = wk.check_contrast("#777777", "#ffffff", font_px=24)
        self.assertEqual(large["required"], 3.0)
        self.assertTrue(large["ok"])
        self.assertEqual(small["required"], 4.5)

    def test_rgb_and_alpha_and_bad_color(self):
        self.assertEqual(
            wk.contrast_ratio("rgb(0,0,0)", "white"), 21.0)
        faded = wk.contrast_ratio("rgba(0,0,0,0.5)", "#ffffff")
        self.assertTrue(3.0 < faded < 5.0)
        with self.assertRaises(wk.WebDesignError):
            wk.contrast_ratio("ليس-لونًا", "#fff")


class TestAudit(unittest.TestCase):
    def test_good_rtl_page_passes(self):
        result = wk.audit_html(GOOD)
        self.assertTrue(result["passed"], result["findings"])
        self.assertEqual(result["score"], 100)
        self.assertTrue(result["rtl_expected"])
        self.assertGreaterEqual(result["counts"]["contrast_pairs"], 2)

    def test_bad_page_measured_findings(self):
        result = wk.audit_html(BAD)
        codes = {f["code"] for f in result["findings"]}
        self.assertFalse(result["passed"])
        for code in ("rtl-dir", "img-alt", "contrast", "font-small",
                     "touch-small", "viewport", "title",
                     "heading-skip"):
            self.assertIn(code, codes)
        self.assertLess(result["score"], 100)

    def test_rtl_physical_properties_flagged(self):
        html = ('<html lang="ar" dir="rtl"><head><title>س</title>'
                '<meta name="viewport" content="x"><style>'
                '.card { margin-left: 10px; text-align: left; }'
                '</style></head><body><h1>س</h1></body></html>')
        codes = {f["code"] for f in wk.audit_html(html)["findings"]}
        self.assertIn("rtl-physical", codes)
        self.assertIn("rtl-align", codes)

    def test_focus_outline_and_reduced_motion(self):
        html = ('<html lang="en"><head><title>x</title>'
                '<meta name="viewport" content="x"><style>'
                'a:focus { outline: none; } .x { animation: spin 1s; }'
                '</style></head><body><h1>x</h1></body></html>')
        codes = {f["code"] for f in wk.audit_html(html)["findings"]}
        self.assertIn("focus-outline", codes)
        self.assertIn("reduced-motion", codes)

    def test_external_css_and_body_bg_assumption_declared(self):
        html = ('<html lang="en"><head><title>x</title>'
                '<meta name="viewport" content="x"></head>'
                '<body><h1>x</h1></body></html>')
        css = ("body { background-color: #ffffff; } "
               ".dim { color: #cccccc; font-size: 16px; }")
        result = wk.audit_html(html, css)
        dim = [r for r in result["contrast"] if r["where"] == ".dim"]
        self.assertTrue(dim and dim[0]["assumed_bg"])
        self.assertFalse(dim[0]["ok"])

    def test_empty_html_rejected(self):
        with self.assertRaises(wk.WebDesignError):
            wk.audit_html("  ")


class TestExtract(unittest.TestCase):
    def test_fallback_selector_wins_and_is_recorded(self):
        result = wk.extract(GOOD, {
            "title": [".missing .headline", "article.story > .headline",
                      "h1"],
        })
        row = result["fields"]["title"]
        self.assertEqual(row["value"], "حكاية اليوم")
        self.assertEqual(row["selector_used"],
                         "article.story > .headline")
        self.assertEqual(row["attempts"][0]["hits"], 0)

    def test_attr_text_regex_and_many(self):
        result = wk.extract(GOOD, {
            "link": {"selectors": ["a.btn::attr(href)"]},
            "price": {"selectors": [".price"], "regex": r"(\d+)"},
            "by_text": ["text:حكاية"],
            "heads": {"selectors": ["h1, h2"], "many": True},
        })
        fields = result["fields"]
        self.assertEqual(fields["link"]["value"], "/story/1")
        self.assertEqual(fields["price"]["value"], "25")
        self.assertIn("حكاية اليوم", fields["by_text"]["value"])
        self.assertEqual(fields["heads"]["value"][0], "عنوان")

    def test_regex_selector_and_missing_optional(self):
        result = wk.extract(GOOD, {
            "num": [r"regex:السعر\s+(\d+)"],
            "nope": [".not-there"],
        })
        self.assertEqual(result["fields"]["num"]["value"], "25")
        self.assertIsNone(result["fields"]["nope"]["value"])
        self.assertFalse(result["fields"]["nope"]["found"])

    def test_required_missing_and_bad_selector(self):
        with self.assertRaises(wk.WebDesignError):
            wk.extract(GOOD, {"x": {"selectors": [".no"],
                                    "required": True}})
        with self.assertRaises(wk.WebDesignError):
            wk.extract(GOOD, {"x": ["div:nth-child(2)"]})

    def test_links_dedupe_and_same_domain(self):
        html = ('<a href="/a">أ</a><a href="/a">مكرر</a>'
                '<a href="https://other.example/b">خارجي</a>'
                '<a href="#top">أعلى</a><a href="mailto:x@y.z">بريد</a>')
        links = wk.extract_links(html, "https://site.example/",
                                 same_domain=True)
        self.assertEqual([l["url"] for l in links],
                         ["https://site.example/a"])


class TestPolicy(unittest.TestCase):
    def test_forbidden_options_refused_by_name(self):
        for opt in ("stealth", "captcha_solver", "cloudflare_bypass",
                    "proxy_rotation", "cookies", "ignore_robots"):
            with self.assertRaises(wk.PolicyError, msg=opt):
                wk.extract(GOOD, {"t": ["h1"]}, **{opt: True})
        # خيار ممنوع مطفأ صراحة لا يمنع العمل المشروع
        wk.extract(GOOD, {"t": ["h1"]}, stealth=False)

    def test_captcha_page_refused(self):
        html = '<html><body><div class="g-recaptcha"></div></body></html>'
        with self.assertRaises(wk.PolicyError):
            wk.extract(html, {"t": ["div"]})

    def test_terms_ack_required_for_source_url(self):
        with self.assertRaises(wk.PolicyError):
            wk.extract(GOOD, {"t": ["h1"]},
                       source_url="https://site.example/page")
        ok = wk.extract(GOOD, {"t": ["h1"]},
                        source_url="https://site.example/page",
                        terms_ack=True)
        self.assertEqual(ok["fields"]["t"]["value"], "عنوان")

    def test_robots_longest_match_and_delay(self):
        denied = wk.robots_allows(ROBOTS, "https://s.example/private/x")
        allowed = wk.robots_allows(
            ROBOTS, "https://s.example/private/public.html")
        open_page = wk.robots_allows(ROBOTS, "https://s.example/story")
        self.assertFalse(denied["allowed"])
        self.assertTrue(allowed["allowed"])  # Allow أطول يفوز
        self.assertTrue(open_page["allowed"])
        self.assertEqual(denied["crawl_delay"], 5.0)

    def test_robots_disallow_blocks_extract(self):
        with self.assertRaises(wk.PolicyError):
            wk.extract(GOOD, {"t": ["h1"]},
                       source_url="https://s.example/private/x",
                       robots_text=ROBOTS, terms_ack=True)


class TestCli(unittest.TestCase):
    def _run(self, argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = wk.main(argv)
        return code, out.getvalue(), err.getvalue()

    def _tmp(self, name, text):
        fd, path = tempfile.mkstemp(suffix=name)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.addCleanup(os.unlink, path)
        return path

    def test_contrast_cli_exit_codes(self):
        code, out, _ = self._run(
            ["contrast", "--fg", "#000", "--bg", "#fff"])
        self.assertEqual(code, 0)
        self.assertIn("21", out)
        code, _, _ = self._run(
            ["contrast", "--fg", "#bbb", "--bg", "#fff"])
        self.assertEqual(code, 1)
        code, _, err = self._run(
            ["contrast", "--fg", "x", "--bg", "#fff"])
        self.assertEqual(code, 2)
        self.assertIn("خطأ", err)

    def test_audit_and_extract_cli_json(self):
        page = self._tmp(".html", GOOD)
        code, out, _ = self._run(["audit", "--html", page, "--json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out)["passed"])
        code, out, _ = self._run(
            ["extract", "--html", page,
             "--field", "title=.nope|h1", "--json"])
        self.assertEqual(code, 0)
        row = json.loads(out)["fields"]["title"]
        self.assertEqual(row["value"], "عنوان")
        self.assertEqual(row["selector_used"], "h1")

    def test_robots_cli_and_policy_error_code(self):
        robots = self._tmp(".txt", ROBOTS)
        code, out, _ = self._run(
            ["robots", "--robots", robots,
             "--url", "https://s.example/private/x"])
        self.assertEqual(code, 1)
        self.assertIn("ممنوع", out)
        page = self._tmp(".html", GOOD)
        code, _, err = self._run(
            ["extract", "--html", page, "--field", "t=h1",
             "--url", "https://s.example/story"])
        self.assertEqual(code, 2)  # بلا --terms-ack
        self.assertIn("شروط", err)


if __name__ == "__main__":
    unittest.main()
