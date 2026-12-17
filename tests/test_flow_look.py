#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
import unittest

from lib import flow_look


class TestFlowLook(unittest.TestCase):
    def test_bible_and_prompt(self):
        bible = flow_look.character_bible(
            "old man", "weathered face", "grey beard",
            "brown galabeya", "scar on left cheek")
        prompt = flow_look.scene_prompt(bible, "sitting by a window")
        self.assertIn("same character in every scene", prompt)
        self.assertIn("35mm lens", prompt)
        self.assertIn("no text in the image", prompt)

    def test_filter_chain(self):
        chain = flow_look.ffmpeg_filter()
        self.assertIn("colorbalance", chain)
        self.assertIn("noise=alls=6", chain)
        self.assertIn("vignette", chain)
        self.assertIn("blend=all_mode=screen", chain)

    def test_validation(self):
        with self.assertRaises(flow_look.FlowLookError):
            flow_look.character_bible("x", "", "h", "c")
        with self.assertRaises(flow_look.FlowLookError):
            flow_look.ffmpeg_filter(grain=99)


    def test_flow_patterns(self):
        bible = flow_look.character_bible(
            "hero", "face", "hair", "clothes")
        prompt = flow_look.scene_prompt(
            bible, "the hero in a village house")
        self.assertTrue(flow_look.prompt_lint(prompt)["ok"])
        entry = flow_look.character_entry(
            "Hero", bible, "face.jpg", "body.jpg")
        self.assertTrue(entry["complete"])
        self.assertIn("same character", flow_look.resolve_mentions(
            "@Hero enters", [entry]))
        with self.assertRaises(flow_look.FlowLookError):
            flow_look.resolve_mentions("@Ghost", [entry])
        with self.assertRaises(flow_look.FlowLookError):
            flow_look.ingredients_plan([{"role": "style"}] * 8)
        self.assertTrue(flow_look.frames_plan("a.jpg")["first"])
        built = flow_look.scene_builder(
            [{"duration": 8}, {"duration": 8, "trim": 2}])
        self.assertEqual(built["total_seconds"], 14)
        hist = flow_look.history_append([], "p1")
        hist = flow_look.history_append(hist, "p2")
        self.assertEqual([h["version"] for h in hist], [1, 2])
        budget = flow_look.credit_budget(6, "lite")
        self.assertEqual(budget["credits"], 60)
        self.assertFalse(budget["within_cap"])
        self.assertFalse(flow_look.confirm_gate(budget)["allowed"])
        self.assertTrue(flow_look.confirm_gate(
            flow_look.credit_budget(2), confirmed=True)["allowed"])
        self.assertEqual(len(flow_look.batch_variants(
            "base", ["a", "a", "b"])), 2)
        self.assertEqual(flow_look.extend_plan(8, 5)["total"], 13)
        self.assertEqual(flow_look.edit_plan("camera", 3)["rounds"], 3)
        with self.assertRaises(flow_look.FlowLookError):
            flow_look.edit_plan("camera", 4)
        self.assertTrue(flow_look.export_check(
            {"width": 720, "height": 1280, "duration": 8})["ok"])
        manifest = flow_look.project_manifest("t", [entry], built, hist)
        self.assertTrue(manifest["fingerprint"])
        plan = flow_look.daily_flow_plan(
            [{"text": "x", "start": 0, "end": 8}])
        self.assertEqual(plan["local_credits"], 0)
        self.assertFalse(plan["confirm_gate"]["allowed"])
        self.assertFalse(plan["cookies_used"])
        self.assertFalse(plan["external_run"])
        self.assertEqual(
            plan["safe_external_ops"]["queue"]["count"], 1)

    def test_cookie_and_external_patterns_safe(self):
        secret = "session" + "id=" + "abc123"
        redacted = flow_look.redact_secrets(
            {"Cookie": secret,
             "note": "Authorization: " + "Bearer " + "xyz"})
        self.assertNotIn("abc123", str(redacted))
        self.assertNotIn("xyz", str(redacted))
        gate = flow_look.cookie_input_gate({"cookie": secret})
        self.assertFalse(gate["allowed"])
        self.assertNotIn("abc123", str(gate))
        self.assertTrue(flow_look.cookie_input_gate(
            {"prompt": "a man in a house"})["allowed"])

        session = flow_look.local_session_plan("story", "scene-2")
        self.assertFalse(session["cookies_used"])
        self.assertFalse(session["account_session_used"])
        queue = flow_look.external_job_queue(
            ["prompt one", "prompt one", "prompt two"])
        self.assertEqual(queue["count"], 2)  # منع التكرار
        self.assertFalse(queue["external_run"])
        job = queue["jobs"][0]
        job = flow_look.job_transition(job, "queue")
        job = flow_look.job_transition(job, "start")
        job = flow_look.job_transition(job, "poll")
        job = flow_look.job_transition(job, "succeed")
        with self.assertRaises(flow_look.FlowLookError):
            flow_look.job_transition(job, "retry")
        failed = dict(queue["jobs"][1], state="failed", attempts=1)
        resume = flow_look.resume_plan([job, failed])
        self.assertEqual(len(resume["skip_completed"]), 1)
        self.assertEqual(len(resume["retry"]), 1)
        self.assertTrue(flow_look.retry_schedule(2, "job")[
            "stop_on_429"])
        self.assertEqual(flow_look.poll_plan()["on_429"][:4], "توقف")
        downloads = flow_look.download_manifest(queue["jobs"])
        self.assertTrue(downloads["verify_before_accept"])
        self.assertTrue(downloads["files"][0]["path"].endswith(".mp4"))

        for interface in ("cookies", "browser_session",
                          "internal_api", "captcha_bypass"):
            self.assertFalse(flow_look.external_operation_gate(
                interface, confirmed=True)["allowed"])
        self.assertTrue(flow_look.external_operation_gate(
            "local")["allowed"])
        self.assertFalse(flow_look.external_operation_gate(
            "official_api", confirmed=False,
            budget=flow_look.credit_budget(1))["allowed"])
        self.assertTrue(flow_look.external_operation_gate(
            "official_api", confirmed=True,
            budget=flow_look.credit_budget(1))["allowed"])
        audit = flow_look.audit_event(
            "planned", {"Authorization": "Bearer abc"})
        self.assertNotIn("abc", str(audit))
        safe = flow_look.safe_external_ops_plan(["prompt"])
        self.assertFalse(safe["cookies_used"])
        self.assertFalse(safe["account_touched"])
        self.assertFalse(safe["external_gate"]["allowed"])


if __name__ == "__main__":
    unittest.main()
