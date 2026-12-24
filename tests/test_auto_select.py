# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات الاختيار التلقائي وبوابة ما قبل النشر (2026-12-24)."""

import unittest

from lib import auto_select as a


class TestSelect(unittest.TestCase):
    def test_daily_story_picks_core_and_reasons(self):
        r = a.select_tools({"video_type": "daily_story",
                            "platform": "facebook",
                            "omar_recording": True,
                            "film_clips_available": True,
                            "has_number_or_deadline": True})
        names = [s["name"] for s in r["selected"]]
        for n in ("hook-kit", "flow-look", "explainer-video",
                  "yolo", "senses-kit", "studio_whisper-ass"):
            self.assertIn(n, names)
        self.assertTrue(all(s["reason_ar"] for s in r["selected"]))
        self.assertTrue(r["ok"])

    def test_no_omar_blocks_and_no_substitute(self):
        r = a.select_tools({"video_type": "top_shorts",
                            "platform": "facebook",
                            "omar_recording": False})
        self.assertFalse(r["ok"])
        self.assertTrue(r["blocked_ar"])
        names = [s["name"] for s in r["selected"]]
        self.assertNotIn("voice-clone-tts", names)

    def test_no_number_excludes_explainer(self):
        r = a.select_tools({"video_type": "daily_story",
                            "platform": "youtube",
                            "omar_recording": True,
                            "has_number_or_deadline": False})
        self.assertNotIn("explainer-video",
                         [s["name"] for s in r["selected"]])
        self.assertIn("youtube-agent-skill",
                      [s["name"] for s in r["selected"]])

    def test_manga_and_unknown_fail_closed(self):
        r = a.select_tools({"video_type": "manga",
                            "platform": "webtoon"})
        self.assertIn("senses-kit", [s["name"] for s in r["selected"]])
        self.assertFalse(a.select_tools(
            {"video_type": "x"})["ok"])
        self.assertFalse(a.select_tools(
            {"platform": "x"})["ok"])

    def test_catalog_names_only(self):
        for vt in a.VIDEO_TYPES:
            r = a.select_tools({"video_type": vt,
                                "omar_recording": True})
            for s in r["selected"]:
                self.assertIn(s["name"], a._CATALOG_NAMES)


class TestGate(unittest.TestCase):
    def _all_pass(self):
        return {k: True for k, _, _ in a.GATE_CHECKS}

    def test_ready(self):
        self.assertEqual(
            a.pre_publish_gate(self._all_pass())["verdict_ar"],
            "جاهز")

    def test_missing_evidence_stops(self):
        g = a.pre_publish_gate({})
        self.assertEqual(g["verdict_ar"], "موقوف")
        self.assertTrue(g["stops_ar"])

    def test_auto_fixable_only(self):
        ev = self._all_pass()
        ev["save_line_second"] = False
        g = a.pre_publish_gate(ev)
        self.assertEqual(g["verdict_ar"], "إصلاح محدد")
        self.assertTrue(g["fixes_ar"])

    def test_tagged_sample_does_not_stop(self):
        ev = self._all_pass()
        ev["moral_family_72h"] = {
            "ok": False, "tagged": True,
            "note_ar": "اقتباس داخل 72 ساعة؛ عيّنة غير نظيفة"}
        g = a.pre_publish_gate(ev)
        self.assertEqual(g["verdict_ar"], "جاهز")
        self.assertTrue(g["tags_ar"])

    def test_no_omar_stops(self):
        ev = self._all_pass()
        ev["omar_recording"] = False
        self.assertEqual(
            a.pre_publish_gate(ev)["verdict_ar"], "موقوف")

    def test_plan_shape(self):
        p = a.plan_auto_select()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertTrue(p["selected"])


if __name__ == "__main__":
    unittest.main()
