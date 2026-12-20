#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حواجز دائمة (2026-12-20): بوابة الدفع وsetup-env و.gitignore.

كل فئة عيب تُغلق بحاجز آلي: راتشت العيوب وحارس التوصيل
في ALWAYS_TESTS، أصول assets لا يخفيها نمط تجاهل عام،
وsetup-env.sh يرفض HOME المؤقت في النسختين المتطابقتين.
"""
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import pre_push_gate as gate

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class TestPermanentGuards(unittest.TestCase):
    def test_ratchet_and_wiring_run_in_every_push_gate(self):
        for name in ("tests.test_defect_ratchet",
                     "tests.test_wiring_guard",
                     "tests.test_permanent_guards"):
            self.assertIn(name, gate.ALWAYS_TESTS)

    def test_assets_not_swallowed_by_media_globs(self):
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "assets", "music"))
            with open(os.path.join(td, ".gitignore"), "w") as f:
                f.write("*.png\n*.mp3\n")
            for rel in ("assets/logo.png", "assets/music/x.mp3",
                        "runs/out.png"):
                full = os.path.join(td, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "wb") as f:
                    f.write(b"x")
            report = gate.compare_with_remote(td, {})
            self.assertIn("assets/logo.png", report["new"])
            self.assertIn("assets/music/x.mp3", report["new"])
            self.assertNotIn("runs/out.png", report["new"])

    def test_setup_env_refuses_temp_home_both_copies(self):
        copies = [os.path.join(ROOT, "setup-env.sh")]
        # النسخة الثانية خارج المستودع (~/workspace/) فتغيب في CI —
        # تُقارن محليًا فقط حيث توجد، ولا يُسقط غيابها الاختبار.
        host_copy = os.path.expanduser("~/workspace/setup-env.sh")
        if os.path.isfile(host_copy):
            copies.append(host_copy)
        texts = []
        for path in copies:
            with open(path, encoding="utf-8") as f:
                texts.append(f.read())
            env = dict(os.environ, HOME="/tmp/fake-home-guard")
            proc = subprocess.run(
                ["bash", path], env=env, capture_output=True,
                text=True, timeout=30)
            self.assertEqual(proc.returncode, 2, path)
            self.assertIn("HOME مؤقت", proc.stderr)
        if len(texts) == 2:
            self.assertEqual(texts[0], texts[1],
                             "نسختا setup-env.sh يجب أن تتطابقا")


if __name__ == "__main__":
    unittest.main()
