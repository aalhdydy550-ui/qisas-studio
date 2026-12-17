#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات صمود تصدير Concat (نمط 0.2.13، مسح 2026-12-13):
فشل التصدير مرة يعيد بدءه على المشروع المحفوظ نفسه بلا إعادة
بناء، وفشله مرتين يرفع ConcatError كما قبل.

تعمل بـ `python3 -m unittest tests.test_concat_export_retry -v`
من مجلد studio. محاكاة MCP على نمط test_concat_no_title_0162.
"""
import os
import tempfile
import unittest
from unittest import mock

from lib import concat_mcp

MANIFEST = {
    "sequence": ["a.png"],
    "phrases": [{"text": "عبارة", "start": 0.0, "end": 2.0}],
}
VIDEO = {"width": 720, "height": 1280, "fps": 30,
         "codec": "h264", "crf": 20}


class FakeMCP:
    """export_wait يرجع الحالات المعطاة بالتتابع."""

    def __init__(self, export_states):
        self.calls = []
        self.export_states = list(export_states)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc):
        return False

    async def call(self, tool, args, timeout=300):
        self.calls.append(tool)
        canned = {
            "project_create": {},
            "timeline_read": {"tracks": []},
            "media_import": {"createdId": "m1"},
            "clips_add_sequence": {},
            "track_add": {"createdId": "t9"},
            "clip_add": {"createdId": "c2"},
            "captions_add": {},
            "project_save": {},
            "export_start": {"job": "j1"},
        }
        if tool == "export_wait":
            return {"state": self.export_states.pop(0)}
        return canned[tool]

    def result(self, res, tool):
        return res


def _run(tmp, export_states):
    fake = FakeMCP(export_states)
    assets = os.path.join(tmp, "assets")
    os.makedirs(os.path.join(assets, "images"))
    os.makedirs(os.path.join(assets, "audio"))
    out_path = os.path.join(tmp, "out.mp4")
    open(out_path, "w").close()
    with mock.patch.object(concat_mcp, "MCP", lambda *a, **k: fake):
        out = concat_mcp.assemble(
            "/bin/false", tmp, "p1", assets, MANIFEST,
            None, out_path, VIDEO, os.path.join(tmp, "log.jsonl"))
    return out, fake.calls


class TestExportRetry(unittest.TestCase):
    def test_failed_once_retries_export_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            out, calls = _run(tmp, ["failed", "done"])
            self.assertEqual(out, os.path.join(tmp, "out.mp4"))
            # التصدير بدأ مرتين، وبناء المشروع مرة واحدة فقط.
            self.assertEqual(calls.count("export_start"), 2)
            self.assertEqual(calls.count("project_create"), 1)
            self.assertEqual(calls.count("captions_add"), 1)

    def test_cancelled_once_retries(self):
        with tempfile.TemporaryDirectory() as tmp:
            _out, calls = _run(tmp, ["cancelled", "done"])
            self.assertEqual(calls.count("export_start"), 2)

    def test_failed_twice_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(concat_mcp.ConcatError):
                _run(tmp, ["failed", "failed"])

    def test_traversing_project_name_rejected_before_rmtree(self):
        # اسم مشروع متجاوز كان يصل إلى rmtree خارج جذر المشاريع
        with tempfile.TemporaryDirectory() as tmp:
            victim = os.path.join(tmp, "victim")
            os.makedirs(victim)
            with self.assertRaises(ValueError):
                concat_mcp.assemble(
                    "/bin/false", os.path.join(tmp, "projects"),
                    "../victim", tmp, MANIFEST, None,
                    os.path.join(tmp, "out.mp4"), VIDEO,
                    os.path.join(tmp, "log.jsonl"))
            self.assertTrue(os.path.isdir(victim))

    def test_success_first_try_unchanged(self):
        with tempfile.TemporaryDirectory() as tmp:
            _out, calls = _run(tmp, ["done"])
            self.assertEqual(calls.count("export_start"), 1)
            self.assertEqual(calls.count("export_wait"), 1)


if __name__ == "__main__":
    unittest.main()
