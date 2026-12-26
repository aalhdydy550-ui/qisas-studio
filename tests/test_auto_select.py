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

    def test_script_hook_label_matches_item38(self):
        # بند 38 المحدّث: الثمن داخل عبارة الهوك نفسها، لا
        # «أول 10 ثوانٍ» التي تسمح بتأخيره للعبارة الثالثة.
        label = dict((k, n) for k, n, _ in a.GATE_CHECKS)[
            "script_hook"]
        self.assertIn("ثمن داخل عبارة الهوك", label)
        self.assertNotIn("أول 10", label)

    def test_plan_shape(self):
        p = a.plan_auto_select()
        self.assertFalse(p["paid"])
        self.assertFalse(p["network"])
        self.assertTrue(p["selected"])


if __name__ == "__main__":
    unittest.main()


class TestToolPlanOrdered(unittest.TestCase):
    def _plan(self, **kw):
        f = {"video_type": "top_shorts", "platform": "facebook",
             "omar_recording": True, "has_number_or_deadline": True}
        f.update(kw)
        return a.tool_plan(f)

    def test_stages_ordered_primary_fallback_excluded(self):
        p = self._plan()
        self.assertEqual([s["key"] for s in p["stages"]],
                         ["hook", "scenes_film", "caption",
                          "assembly", "evaluation"])
        for s in p["stages"]:
            roles = [t["role_ar"] for t in s["tools"]]
            self.assertEqual(roles.count("أساسي"), 1)
            self.assertTrue(all(t["reason_ar"]
                                for t in s["tools"]))
        film = {t["tool"]: t["role_ar"]
                for t in p["stages"][1]["tools"]}
        self.assertEqual(film["flow-look"], "مستبعد")
        self.assertEqual(film["google-vids-patterns"], "أساسي")

    def test_assembly_primary_ours_moneyprinter_backup(self):
        p = self._plan()
        assembly = {t["tool"]: t for t in p["stages"][3]["tools"]}
        self.assertEqual(p["stages"][3]["key"], "assembly")
        self.assertEqual(assembly["studio_produce"]["role_ar"],
                         "أساسي")
        self.assertEqual(assembly["moneyprinterturbo"]["role_ar"],
                         "احتياطي")
        # حدوده موثقة في الخطة نفسها لا في تقرير جانبي
        self.assertIn("كابشن عبارات مجمّدة",
                      assembly["moneyprinterturbo"]["limit_ar"])
        self.assertIn("لا نشر مباشر",
                      assembly["moneyprinterturbo"]["limit_ar"])
        names = [s["name"] for s in a.select_tools(
            {"video_type": "daily_story", "platform": "facebook",
             "omar_recording": True})["selected"]]
        self.assertIn("moneyprinterturbo", names)

    def test_flow_primary_when_clips_available(self):
        p = self._plan(film_clips_available=True)
        film = {t["tool"]: t["role_ar"]
                for t in p["stages"][1]["tools"]}
        self.assertEqual(film["flow-look"], "أساسي")
        self.assertEqual(film["google-vids-patterns"], "مستبعد")

    def test_execution_log_proves_actual_use(self):
        p = self._plan()
        log = a.execution_log(p, {
            "evaluation": {"tool": "yolo", "ok": True,
                           "metric_ar": "شخص 91%"}})
        self.assertEqual(log["used_count"], 1)
        self.assertFalse(log["publish_blocked"])
        self.assertIn("لم تُنفذ بعد",
                      [r["status_ar"] for r in log["rows"]])

    def test_execution_log_rejects_excluded_tool(self):
        p = self._plan()
        log = a.execution_log(p, {
            "scenes_film": {"tool": "flow-look", "ok": True}})
        self.assertEqual(log["used_count"], 0)
        self.assertTrue(log["invalid_ar"])

    def test_no_omar_blocks_publish_in_log(self):
        p = self._plan(omar_recording=False)
        self.assertTrue(a.execution_log(p)["publish_blocked"])

    def test_render_and_plan_shape(self):
        p = self._plan()
        text = a.render_tool_plan_ar(p, a.execution_log(p))
        self.assertIn("أساسي", text)
        self.assertIn("سجل التنفيذ الفعلي", text)
        self.assertEqual(a.plan_auto_select()["stages"],
                         ["hook", "scenes_film", "caption",
                          "assembly", "evaluation"])
