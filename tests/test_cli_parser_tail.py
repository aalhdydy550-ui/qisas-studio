#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تقسيم studio.py (2026-12-26): تعريفات آخر 62 أمرًا في
lib/cli_parser_tail.py — التسجيل بنفس الترتيب، وstudio.py
يبقى تحت حد 900KB لدفعات push-files."""
import os
import unittest

from lib.argparse_ar import ArabicArgumentParser
from lib.cli_parser_tail import register_tail_commands

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _build():
    ap = ArabicArgumentParser(prog="studio")
    sub = ap.add_subparsers(dest="cmd", required=True,
                            parser_class=ArabicArgumentParser)
    register_tail_commands(sub, ArabicArgumentParser)
    return ap, sub


class TestCliParserTail(unittest.TestCase):
    def test_registers_62_commands_in_original_order(self):
        _ap, sub = _build()
        names = list(sub.choices)
        self.assertEqual(len(names), 62)
        self.assertEqual(names[0], "clip-rank")
        self.assertEqual(names[1], "round-state")
        self.assertEqual(names[-1], "ops")
        self.assertEqual(len(set(names)), 62)

    def test_moved_command_defaults_unchanged(self):
        ap, _sub = _build()
        args = ap.parse_args(["round-state", "show"])
        self.assertEqual(args.cmd, "round-state")
        self.assertEqual(args.file, "round-state.json")
        args = ap.parse_args(
            ["ops", "remind", "--slot", "09:00"])
        self.assertEqual(args.cmd, "ops")
        self.assertEqual(args.ops_cmd, "remind")
        self.assertEqual(args.platform, "facebook")

    def test_studio_py_under_push_limit(self):
        size = os.path.getsize(os.path.join(ROOT, "studio.py"))
        self.assertLess(size, 900_000)


if __name__ == "__main__":
    unittest.main()
