# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات reach-kit — أنماط Agent Reach من الصفر، بلا كوكيز."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from lib import reach_kit as rk  # noqa: E402


class TestChannels(unittest.TestCase):
    def test_no_cookie_backends_anywhere(self):
        for row in rk.channels()["channels"]:
            self.assertEqual(row["cookie_backends"], 0)
            for b in row["backends"]:
                self.assertIn(b["auth"], ("none", "official"))

    def test_ordered_backends(self):
        web = [r for r in rk.channels()["channels"]
               if r["channel"] == "web"][0]
        self.assertEqual(web["backends"][0]["name"], "agent-reach")


class TestDoctor(unittest.TestCase):
    def test_first_healthy_is_active(self):
        def probe(kind, target):
            return (target != "agent-reach"), "مسبار وهمي"
        result = rk.doctor(probe=probe)
        web = [r for r in result["channels"]
               if r["channel"] == "web"][0]
        self.assertEqual(web["active_backend"], "research-kit")
        self.assertEqual(web["backends"][0]["status"], "missing")
        self.assertTrue(web["backends"][0]["fix_ar"])

    def test_all_missing_is_broken_with_fixes(self):
        result = rk.doctor(probe=lambda k, t: (False, "غائب"))
        # القنوات ذات الخلفية المعلنة وحدها تنجو بالمسبار الحقيقي؛
        # هنا المسبار الوهمي يفشل الكل فيجب أن تُكسر كلها.
        self.assertEqual(result["ready"], 0)
        for row in result["channels"]:
            self.assertEqual(row["status"], "broken")
            self.assertTrue(all(b["fix_ar"] for b in row["backends"]))

    def test_real_doctor_shape(self):
        result = rk.doctor()
        self.assertEqual(result["total"], len(rk.CHANNELS))
        self.assertGreaterEqual(result["ready"], 1)


class TestRoute(unittest.TestCase):
    def test_github_routes_to_github(self):
        r = rk.route("https://github.com/Panniantong/Agent-Reach")
        self.assertEqual(r["channel"], "github")
        self.assertFalse(r["rejected"])

    def test_youtube_routes(self):
        self.assertEqual(
            rk.route("https://youtu.be/abc")["channel"], "youtube")

    def test_cookie_platforms_rejected(self):
        for url in ("https://x.com/user/status/1",
                    "https://www.xiaohongshu.com/explore/1",
                    "https://instagram.com/p/1"):
            r = rk.route(url)
            self.assertTrue(r["rejected"], url)
            self.assertIn("كوكيز", r["reason_ar"])
            self.assertTrue(r["alternative_ar"])

    def test_unknown_host_is_web(self):
        self.assertEqual(
            rk.route("https://example.org/page")["channel"], "web")

    def test_empty_url_raises(self):
        with self.assertRaises(rk.ReachError):
            rk.route("")


class TestInstallPlan(unittest.TestCase):
    def test_dry_run_never_executes(self):
        plan = rk.install_plan("web")
        self.assertTrue(plan["dry_run"])
        self.assertFalse(plan["executes"])
        self.assertIn("لا تنزيل", plan["safety_ar"])

    def test_unknown_channel_raises(self):
        with self.assertRaises(rk.ReachError):
            rk.install_plan("twitter")


class TestHuman(unittest.TestCase):
    def test_human_renders_all_shapes(self):
        for result in (rk.channels(), rk.doctor(),
                       rk.route("https://github.com/a/b"),
                       rk.route("https://x.com/a"),
                       rk.install_plan("rss")):
            self.assertTrue(rk._human(result).strip())


if __name__ == "__main__":
    unittest.main()
