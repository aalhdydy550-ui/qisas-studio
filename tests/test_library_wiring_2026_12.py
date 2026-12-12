#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات جولة «اعمل الاحسن» (2026-12-12).

ثلاثة قرارات معلّقة: أسرار يوتيوب خارج شجرة المستودع
(~/.config/qisas-studio)، وتوصيل الوحدات المكتبية بأوامر CLI
(compress-output/tools-compact/puppet/stage-gate)، وبقاء
tool_loop وcall_with_downgrade مكتبة موثقة السبب. بلا شبكة.
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import types
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

import studio
from lib import accounts
from lib import stage_gate


def _args(**kw):
    return types.SimpleNamespace(**kw)


def _run(fn, *a):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = fn(*a)
    return rc, buf.getvalue()


class TestSecretsOutsideTree(unittest.TestCase):
    def test_defaults_point_outside_repo(self):
        for path in (studio.DEFAULT_CLIENT_SECRETS_PATH,
                     studio.DEFAULT_YOUTUBE_TOKEN_PATH):
            self.assertIn(os.path.join(".config", "qisas-studio"),
                          path)
            self.assertFalse(
                path.startswith(studio.STUDIO_DIR + os.sep), path)
        self.assertTrue(accounts.DEFAULT_CLIENT_SECRETS_PATH
                        .startswith("~/.config/qisas-studio/"))
        self.assertTrue(accounts.DEFAULT_TOKEN_PATH
                        .startswith("~/.config/qisas-studio/"))

    def test_config_defaults_use_secrets_dir(self):
        publish = studio.DEFAULTS["publish"]
        self.assertEqual(publish["youtube_client_secrets"],
                         studio.DEFAULT_CLIENT_SECRETS_PATH)
        self.assertEqual(publish["youtube_token"],
                         studio.DEFAULT_YOUTUBE_TOKEN_PATH)

    def test_example_config_points_outside_tree(self):
        path = os.path.join(studio.STUDIO_DIR, "config.example.yaml")
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(
            'youtube_client_secrets: '
            '"~/.config/qisas-studio/client_secrets.json"', text)
        self.assertIn(
            'youtube_token: '
            '"~/.config/qisas-studio/youtube-token.json"', text)


class TestCompressOutputCli(unittest.TestCase):
    def test_compress_file_keeps_failure(self):
        with tempfile.TemporaryDirectory() as td:
            log = os.path.join(td, "suite.log")
            with open(log, "w", encoding="utf-8") as fh:
                fh.write("test_a ... ok\ntest_b ... FAIL\n"
                         "Ran 2 tests\nFAILED (failures=1)\n")
            rc, out = _run(studio.cmd_compress_output,
                           _args(file=log, kind=None, command=None,
                                 detail=None), None)
        self.assertEqual(rc, 0)
        self.assertIn("أسطر محذوفة", out)

    def test_missing_file_is_code_2(self):
        rc, out = _run(studio.cmd_compress_output,
                       _args(file="/nonexistent/x.log", kind=None,
                             command=None, detail=None), None)
        self.assertEqual(rc, 2)
        self.assertIn("تعذّرت قراءة", out)

    def test_disallowed_command_refused(self):
        with tempfile.TemporaryDirectory() as td:
            log = os.path.join(td, "x.log")
            with open(log, "w", encoding="utf-8") as fh:
                fh.write("hello\n")
            rc, out = _run(
                studio.cmd_compress_output,
                _args(file=log, kind=None,
                      command="rm -rf /tmp/x", detail=None), None)
        self.assertEqual(rc, 2)


class TestToolsCompactCli(unittest.TestCase):
    def test_describe_known_and_unknown(self):
        rc, out = _run(studio.cmd_tools_compact,
                       _args(tools_cmd="describe", name="doctor"),
                       None)
        self.assertEqual(rc, 0)
        self.assertIn("أداة: doctor", out)
        rc, out = _run(studio.cmd_tools_compact,
                       _args(tools_cmd="describe", name="nope-xyz"),
                       None)
        self.assertEqual(rc, 2)

    def test_instructions_core_only(self):
        rc, out = _run(studio.cmd_tools_compact,
                       _args(tools_cmd="instructions"), None)
        self.assertEqual(rc, 0)
        self.assertIn("doctor", out)


class TestPuppetCli(unittest.TestCase):
    def test_poses(self):
        rc, out = _run(studio.cmd_puppet,
                       _args(puppet_cmd="poses"), None)
        self.assertEqual(rc, 0)
        for name in ("rest", "reach", "offer", "receive",
                     "retract"):
            self.assertIn(name, out)

    def test_render_writes_frames_and_qa(self):
        with tempfile.TemporaryDirectory() as td:
            out_dir = os.path.join(td, "puppet")
            rc, out = _run(studio.cmd_puppet,
                           _args(puppet_cmd="render",
                                 out_dir=out_dir, name="puppet",
                                 fps=6), None)
            self.assertEqual(rc, 0)
            self.assertTrue(os.path.isfile(
                os.path.join(out_dir, "frame-0000.png")))
            self.assertTrue(os.path.isfile(
                os.path.join(out_dir, "beauty.png")))
            with open(os.path.join(out_dir, "qa.json"),
                      encoding="utf-8") as fh:
                json.load(fh)
        self.assertIn("المراجعة البصرية", out)


class TestStageGateCli(unittest.TestCase):
    def _gate(self, td, **kw):
        kw.setdefault("state", os.path.join(td, "gate.json"))
        return _run(studio.cmd_stage_gate, _args(**kw), None)

    def test_full_flow_and_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            checks = os.path.join(td, "checks.json")
            inputs = os.path.join(td, "inputs.json")
            sample = os.path.join(td, "sample.bin")
            for path, data in ((checks, {"piper": True}),
                               (inputs, {"script": "x"})):
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump(data, fh)
            with open(sample, "wb") as fh:
                fh.write(b"sample")
            rc, out = self._gate(td, gate_cmd="status")
            self.assertEqual(rc, 0)
            self.assertIn("doctor", out)
            for cmd, kw in (
                    ("doctor", {"input": checks}),
                    ("validate", {"input": inputs}),
                    ("preview", {"sample": sample, "seconds": 20}),
                    ("approve", {"note": "ok", "settings": None}),
                    ("render", {})):
                rc, out = self._gate(td, gate_cmd=cmd, **kw)
                self.assertEqual(rc, 0, (cmd, out))
            rc, out = self._gate(td, gate_cmd="status")
            self.assertIn("render", out)
            self.assertIn("نعم", out)

    def test_render_without_approval_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            rc, out = self._gate(td, gate_cmd="render")
            self.assertEqual(rc, 1)

    def test_missing_sample_named(self):
        with tempfile.TemporaryDirectory() as td:
            checks = os.path.join(td, "checks.json")
            inputs = os.path.join(td, "inputs.json")
            for path in (checks, inputs):
                with open(path, "w", encoding="utf-8") as fh:
                    json.dump({}, fh)
            self._gate(td, gate_cmd="doctor", input=checks)
            self._gate(td, gate_cmd="validate", input=inputs)
            rc, out = self._gate(
                td, gate_cmd="preview",
                sample=os.path.join(td, "nope.bin"), seconds=20)
            self.assertEqual(rc, 1)
            self.assertIn("غير موجود", out)

    def test_dict_round_trip_and_corrupt(self):
        gate = stage_gate.StageGate()
        gate.run_doctor({"piper": True})
        restored = stage_gate.StageGate.from_dict(gate.to_dict())
        self.assertEqual(restored.state, "validate")
        with self.assertRaises(stage_gate.StageGateError):
            stage_gate.StageGate.from_dict({"state": "nope"})
        with self.assertRaises(stage_gate.StageGateError):
            stage_gate.StageGate.from_dict("nope")


class TestReadonlyClassification(unittest.TestCase):
    def test_new_readonly_invocations(self):
        self.assertTrue(studio._is_readonly_invocation(
            _args(cmd="compress-output")))
        self.assertTrue(studio._is_readonly_invocation(
            _args(cmd="tools-compact")))
        self.assertTrue(studio._is_readonly_invocation(
            _args(cmd="puppet", puppet_cmd="poses")))
        self.assertFalse(studio._is_readonly_invocation(
            _args(cmd="puppet", puppet_cmd="render")))
        self.assertTrue(studio._is_readonly_invocation(
            _args(cmd="stage-gate", gate_cmd="status")))
        self.assertFalse(studio._is_readonly_invocation(
            _args(cmd="stage-gate", gate_cmd="approve")))


if __name__ == "__main__":
    unittest.main()
