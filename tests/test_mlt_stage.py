# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات وحدة render_mlt في lib/mlt_stage (بلا ريندر حقيقي):
إعادة المحاولة مرة واحدة عند انتهاء المهلة (عيب 2026-11-28:
ريندر علّق 900ث مرة واحدة أثناء المجموعة الكاملة تحت ضغط)."""
import os
import subprocess
import tempfile
import unittest
from unittest import mock

from lib import mlt_stage


def _proc_mock():
    proc = mock.Mock()
    # pid غير موجود — killpg يرفع ProcessLookupError فيُلتقط.
    proc.pid = 999999
    proc.returncode = 0
    proc.wait.return_value = 0
    return proc


class TestRenderMltRetry(unittest.TestCase):
    def test_timeout_retried_once_then_succeeds(self):
        with tempfile.TemporaryDirectory() as td:
            mlt = os.path.join(td, "t.mlt")
            out = os.path.join(td, "t.mp4")
            with open(mlt, "w", encoding="utf-8") as f:
                f.write("<mlt></mlt>")
            first = _proc_mock()
            first.communicate.side_effect = subprocess.TimeoutExpired(
                cmd="melt", timeout=900)
            second = _proc_mock()

            def _second_communicate(timeout=None):
                with open(out, "wb") as f:
                    f.write(b"fake-mp4")
                return ("", "")

            second.communicate.side_effect = _second_communicate
            with mock.patch("lib.mlt_stage.find_melt",
                            return_value="/usr/bin/melt"), \
                    mock.patch("lib.mlt_stage.subprocess.Popen",
                               side_effect=[first, second]) as popen:
                result = mlt_stage.render_mlt(mlt, out, timeout=900)
            self.assertEqual(popen.call_count, 2)
            self.assertEqual(result["output"], out)
            self.assertTrue(os.path.isfile(out))

    def test_timeout_twice_raises(self):
        with tempfile.TemporaryDirectory() as td:
            mlt = os.path.join(td, "t.mlt")
            out = os.path.join(td, "t.mp4")
            with open(mlt, "w", encoding="utf-8") as f:
                f.write("<mlt></mlt>")
            proc = _proc_mock()
            proc.communicate.side_effect = subprocess.TimeoutExpired(
                cmd="melt", timeout=900)
            with mock.patch("lib.mlt_stage.find_melt",
                            return_value="/usr/bin/melt"), \
                    mock.patch("lib.mlt_stage.subprocess.Popen",
                               return_value=proc):
                with self.assertRaises(mlt_stage.MltError) as ctx:
                    mlt_stage.render_mlt(mlt, out, timeout=900)
            self.assertIn("محاولتين", str(ctx.exception))
            self.assertEqual(proc.communicate.call_count, 2)

    def test_failure_still_raises_without_retry(self):
        with tempfile.TemporaryDirectory() as td:
            mlt = os.path.join(td, "t.mlt")
            out = os.path.join(td, "t.mp4")
            with open(mlt, "w", encoding="utf-8") as f:
                f.write("<mlt></mlt>")
            proc = _proc_mock()
            proc.returncode = 1
            proc.communicate.return_value = ("", "boom")
            with mock.patch("lib.mlt_stage.find_melt",
                            return_value="/usr/bin/melt"), \
                    mock.patch("lib.mlt_stage.subprocess.Popen",
                               return_value=proc) as popen:
                with self.assertRaises(mlt_stage.MltError):
                    mlt_stage.render_mlt(mlt, out, timeout=900)
            self.assertEqual(popen.call_count, 1)


if __name__ == "__main__":
    unittest.main()
