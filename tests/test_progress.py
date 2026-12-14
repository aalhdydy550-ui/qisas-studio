#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مؤشر التقدم (lib.progress — تحسينات UX بند 2).

stderr فقط، ويُعطَّل مع --json أو stderr غير الطرفية أو
متغير البيئة، ولا يرفع استثناءً أبدًا.
"""
import io
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import progress as progress_lib


class FakeTTY(io.StringIO):
    def isatty(self):
        return True


class BrokenStream:
    def isatty(self):
        return True

    def write(self, _text):
        raise OSError("مكسور")

    def flush(self):
        raise OSError("مكسور")


class TestProgressEnabled(unittest.TestCase):
    def test_tty_enabled(self):
        self.assertTrue(progress_lib.progress_enabled(
            stream=FakeTTY(), environ={}))

    def test_non_tty_disabled(self):
        self.assertFalse(progress_lib.progress_enabled(
            stream=io.StringIO(), environ={}))

    def test_json_mode_disabled_even_on_tty(self):
        self.assertFalse(progress_lib.progress_enabled(
            json_mode=True, stream=FakeTTY(), environ={}))

    def test_env_disables(self):
        for value in ("1", "true", "yes"):
            self.assertFalse(progress_lib.progress_enabled(
                stream=FakeTTY(),
                environ={progress_lib.NO_PROGRESS_ENV: value}), value)

    def test_env_falsey_does_not_disable(self):
        for value in ("", "0", "false", "no"):
            self.assertTrue(progress_lib.progress_enabled(
                stream=FakeTTY(),
                environ={progress_lib.NO_PROGRESS_ENV: value}), value)

    def test_term_dumb_disables(self):
        self.assertFalse(progress_lib.progress_enabled(
            stream=FakeTTY(), environ={"TERM": "dumb"}))

    def test_explicit_false_disables(self):
        self.assertFalse(progress_lib.progress_enabled(
            enabled=False, stream=FakeTTY(), environ={}))

    def test_explicit_true_does_not_override_gates(self):
        self.assertFalse(progress_lib.progress_enabled(
            enabled=True, json_mode=True, stream=FakeTTY(),
            environ={}))
        self.assertFalse(progress_lib.progress_enabled(
            enabled=True, stream=io.StringIO(), environ={}))


class TestProgressRendering(unittest.TestCase):
    def test_steps_write_bar_to_stream_only(self):
        stream = FakeTTY()
        bar = progress_lib.Progress(total=2, label="فحص",
                                    stream=stream, environ={},
                                    min_interval=0)
        self.assertTrue(bar.enabled)
        bar.step("الأولى")
        bar.step("الثانية")
        bar.done("انتهى الفحص")
        out = stream.getvalue()
        self.assertIn("1/2", out)
        self.assertIn("2/2", out)
        self.assertIn("الأولى", out)
        self.assertTrue(out.endswith("انتهى الفحص\n"))

    def test_disabled_writes_nothing(self):
        stream = io.StringIO()  # ليست طرفية
        bar = progress_lib.Progress(total=2, stream=stream,
                                    environ={}, min_interval=0)
        self.assertFalse(bar.enabled)
        bar.step("خطوة")
        bar.done("انتهى")
        self.assertEqual(stream.getvalue(), "")

    def test_json_mode_writes_nothing(self):
        stream = FakeTTY()
        bar = progress_lib.make_progress(total=2, json_mode=True,
                                         stream=stream, environ={})
        bar.step("خطوة")
        bar.done("انتهى")
        self.assertEqual(stream.getvalue(), "")

    def test_broken_stream_never_raises(self):
        bar = progress_lib.Progress(total=1, stream=BrokenStream(),
                                    environ={}, min_interval=0)
        bar.step("خطوة")   # لا استثناء
        bar.done("انتهى")  # لا استثناء
        self.assertFalse(bar.enabled)

    def test_context_manager_clears_on_error(self):
        stream = FakeTTY()
        with self.assertRaises(RuntimeError):
            with progress_lib.Progress(total=1, stream=stream,
                                       environ={},
                                       min_interval=0) as bar:
                bar.step("خطوة")
                raise RuntimeError("عطل")
        self.assertNotIn("انتهى", stream.getvalue())


if __name__ == "__main__":
    unittest.main()
