#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""انحدار توصيل بوابات الخصوصية (JellyKit 2026-12-23)
بخطة اليوم الإنتاجية: معالجة محلية بلا رفع أصل، وفحص
شبكة + نطاق رسمي قبل ثقة أي موقع، ورفض مغلق عند الغموض.
بلا شبكة إطلاقًا — ai_fn مزيف محقون والرصد مدخل جاهز."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import daily

QUEUE_TEXT = """# طابور قصص

## في الانتظار

4. **العنزة المباركة** — تحتاج جزأين
"""


def _cfg(tmpdir, privacy=None, balance=750):
    queue = os.path.join(tmpdir, "queue.md")
    with open(queue, "w", encoding="utf-8") as f:
        f.write(QUEUE_TEXT)
    cfg = {
        "paths": {"queue_file": queue,
                  "videos_dir": os.path.join(tmpdir, "videos"),
                  "runs_dir": os.path.join(tmpdir, "runs")},
        "publish": {"page_id": "1048148471706586"},
        "veo": {"balance_units": balance},
        "daily_ai": {"enabled": True},
    }
    if privacy is not None:
        cfg["privacy"] = privacy
    return cfg


def _ready(story):
    return True, "anza", "anza-part1", ""


def _fake_ai(calls):
    def ai_fn(task, prompt, **kw):
        calls.append({"task": task, "kw": kw})
        text = ("هوك قوي يوقف التمرير؟" if task == "hook"
                else "كابشن مشوّق بلا حرق للنهاية")
        return {"task": task, "provider": "fake", "text": text,
                "cached": False, "quality_retries": 0,
                "score": {"score": 90}}
    return ai_fn


class TestDailyPrivacyGate(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def _plan(self, cfg, calls, slot="evening", **kw):
        return daily.plan_daily(
            cfg, slot, moral="الصبر مفتاح الفرج.",
            ready_fn=_ready, ai_fn=_fake_ai(calls), **kw)

    def test_default_public_intended_keeps_production_route(self):
        calls = []
        plan = self._plan(_cfg(self.tmp), calls)
        priv = plan["privacy"]
        self.assertEqual(priv["sensitivity"], "public")
        self.assertEqual(priv["sensitivity_source"],
                         "default_public_intended")
        self.assertTrue(priv["ai"]["allowed"])
        self.assertEqual(priv["ai"]["route"],
                         "external_conditional")
        self.assertEqual([c["task"] for c in calls],
                         ["hook", "caption"])
        self.assertTrue(all(c["kw"]["private"] is False
                            for c in calls))
        self.assertIn("الخصوصية:", daily.format_plan(plan))

    def test_sensitive_without_local_blocks_ai_and_veo(self):
        calls = []
        cfg = _cfg(self.tmp, privacy={"sensitivity": "sensitive"})
        plan = self._plan(cfg, calls, slot="morning")
        self.assertEqual(calls, [])  # لا إرسال أصلًا
        self.assertEqual(plan["ai"]["hook"]["status"],
                         "blocked_privacy")
        self.assertTrue(plan["ai"]["privacy_blocked"])
        self.assertEqual(plan["hook"], plan["title"])
        self.assertEqual(plan["caption_source"],
                         "manual-fallback")
        # Veo/Flow محجوب والبديل المحلي، بلا خطة مشاهد خارجية
        self.assertEqual(plan["path"], "openmontage")
        self.assertIsNone(plan["scene_plan"])
        self.assertFalse(plan["privacy"]["ok"])
        self.assertTrue(any("محجوب بالخصوصية" in w
                            for w in plan["warnings"]))

    def test_sensitive_with_local_ai_is_private_only(self):
        calls = []
        cfg = _cfg(self.tmp, privacy={
            "sensitivity": "internal",
            "local_ai_available": True})
        plan = self._plan(cfg, calls)
        self.assertEqual(plan["privacy"]["ai"]["route"], "local")
        self.assertTrue(plan["privacy"]["ai"]["private"])
        self.assertEqual(len(calls), 2)
        self.assertTrue(all(c["kw"]["private"] is True
                            for c in calls))

    def test_ambiguous_sensitivity_fails_closed(self):
        for bad in ("secret-ish", 123, True):
            calls = []
            cfg = _cfg(self.tmp, privacy={"sensitivity": bad})
            plan = self._plan(cfg, calls)
            self.assertEqual(plan["privacy"]["sensitivity"],
                             "sensitive")
            self.assertEqual(
                plan["privacy"]["sensitivity_source"],
                "ambiguous_fail_closed")
            self.assertEqual(calls, [])
        # قسم مشوه كليًا غموض أيضًا
        gate = daily.privacy_gate_daily(
            {"privacy": "نعم"}, ai_enabled=True)
        self.assertEqual(gate["sensitivity"], "sensitive")
        self.assertFalse(gate["ai"]["allowed"])

    def test_external_site_claiming_local_needs_network_proof(self):
        site = {"name": "أداة صور", "url": "https://tool.example/app",
                "official_domains": ["tool.example"],
                "claims_local": True}
        calls = []
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), calls)
        verdict = plan["privacy"]["external_sites"][0]
        self.assertFalse(verdict["approved"])
        self.assertEqual(plan["privacy"]["blocked_sites"],
                         ["أداة صور"])
        self.assertTrue(any("أداة صور" in w
                            for w in plan["warnings"]))
        self.assertIn("محجوب", daily.format_plan(plan))
        # رصد نظيف: GET لمضيف الصفحة فقط بلا جسم = ثقة
        site["network_requests"] = [{
            "method": "GET",
            "url": "https://tool.example/app.js",
            "bytes_sent": 0}]
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), [])
        verdict = plan["privacy"]["external_sites"][0]
        self.assertTrue(verdict["approved"])
        self.assertEqual(verdict["route"],
                         "external_verified_local")
        self.assertTrue(verdict["trusted_site"])
        # طلب POST واحد يكذّب ادعاء بلا رفع
        site["network_requests"].append({
            "method": "POST",
            "url": "https://tool.example/upload",
            "bytes_sent": 10})
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), [])
        self.assertFalse(
            plan["privacy"]["external_sites"][0]["approved"])

    def test_impersonator_domain_blocked_despite_clean_network(self):
        site = {"name": "JellyKit شبيه",
                "url": "https://jellykit.ai/tool",
                "official_domains": ["jellykit.site"],
                "claims_local": True,
                "network_requests": [{
                    "method": "GET",
                    "url": "https://jellykit.ai/app.js",
                    "bytes_sent": 0}]}
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), [])
        verdict = plan["privacy"]["external_sites"][0]
        self.assertFalse(verdict["approved"])
        self.assertFalse(verdict["trusted_site"])

    def test_upload_site_needs_explicit_acknowledgement(self):
        site = {"name": "محرر سحابي",
                "url": "https://editor.example/",
                "official_domains": ["editor.example"],
                "claims_local": False}
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), [])
        self.assertFalse(
            plan["privacy"]["external_sites"][0]["approved"])
        site["upload_acknowledged"] = True
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), [])
        verdict = plan["privacy"]["external_sites"][0]
        self.assertTrue(verdict["approved"])
        self.assertEqual(verdict["route"],
                         "external_conditional")
        # claims_local غامض = رفض ولو النطاق رسميًا
        del site["claims_local"]
        plan = self._plan(_cfg(self.tmp, privacy={
            "external_sites": [site]}), [])
        self.assertFalse(
            plan["privacy"]["external_sites"][0]["approved"])

    def test_sensitive_site_with_local_never_trusts_site(self):
        site = {"name": "أداة خارجية",
                "url": "https://tool.example/",
                "official_domains": ["tool.example"],
                "claims_local": True}
        plan = self._plan(_cfg(self.tmp, privacy={
            "sensitivity": "sensitive",
            "local_processing_available": True,
            "external_sites": [site]}), [])
        verdict = plan["privacy"]["external_sites"][0]
        self.assertTrue(verdict["approved"])
        self.assertEqual(verdict["route"], "local")
        self.assertFalse(verdict["trusted_site"])

    def test_malformed_external_sites_fail_closed(self):
        gate = daily.privacy_gate_daily(
            {"privacy": {"external_sites": "tool.example"}})
        self.assertEqual(gate["blocked_sites"],
                         ["external_sites"])
        self.assertFalse(gate["ok"])
        gate = daily.privacy_gate_daily(
            {"privacy": {"external_sites": ["tool.example", 7]}})
        self.assertEqual(len(gate["blocked_sites"]), 2)
        self.assertFalse(gate["ok"])

    def test_ready_video_local_route_checks_magic(self):
        videos = os.path.join(self.tmp, "videos")
        os.makedirs(videos, exist_ok=True)
        fake = os.path.join(videos, "fake.mp4")
        with open(fake, "wb") as f:
            f.write(b"not a real mp4 at all")
        plan = self._plan(_cfg(self.tmp), [], video=fake)
        route = plan["privacy"]["video_local_route"]
        self.assertFalse(route["ok"])
        self.assertTrue(any("بلا توجيه محلي آمن" in w
                            for w in plan["warnings"]))
        real = os.path.join(videos, "real.mp4")
        with open(real, "wb") as f:
            f.write(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 32)
        plan = self._plan(_cfg(self.tmp), [], video=real)
        route = plan["privacy"]["video_local_route"]
        self.assertTrue(route["ok"])
        self.assertTrue(route["local"])
        self.assertEqual(route["command"], "compress-output")


if __name__ == "__main__":
    unittest.main()
