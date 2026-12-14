#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس الكود الميت — مسح جودة 2026-12-14.

المسح وجد 41 موضعًا (ruff ‏F401/F811/F841): استيرادات غير
مستخدمة، وكتلة استيراد مكررة كاملة في ``lib/social_publish.py``،
ومتغيرات محلية ميتة. لا ruff في CI، فهذا الحارس stdlib فقط
(``ast``) ويمنع عودة صنفين قابلين للفحص الحتمي:

- استيراد الاسم الكامل نفسه مرتين في أعلى الوحدة
  (``import urllib.error`` + ``import urllib.request`` مشروع —
  المسار الكامل مختلف؛ المكرر هو المسار نفسه حرفيًا).
- استيراد (علوي أو محلي) لا يُستعمل اسمه في أي موضع بالملف
  ولا يظهر في نصوصه (ذكر الاسم في سلسلة — قائمة إعادة تصدير
  أو هدف patch — يُحسب استعمالًا تحفظيًا) ولا يحمل ``noqa``.

المتغيرات المحلية الميتة (F841) خارج هذا الحارس: فحصها
الحتمي يحتاج تحليل تدفق، ومواضعها الـ13 أُصلحت يدويًا في
المسح نفسه.
"""
import ast
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

FILES = (
    [ROOT / "studio.py", ROOT / "client_orders.py",
     ROOT / "make_quote_cards.py"]
    + sorted((ROOT / "lib").glob("*.py"))
    + sorted((ROOT / "scripts").glob("*.py"))
)


def _imports(tree):
    """كل الاستيرادات: (سطر، مسار كامل، اسم مربوط)."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name,
                              alias.asname
                              or alias.name.split(".")[0]))
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    continue
                found.append((node.lineno,
                              "%s.%s" % (node.module, alias.name),
                              alias.asname or alias.name))
    return found


class TestDeadCodeGuard(unittest.TestCase):
    def test_no_duplicate_top_level_imports(self):
        problems = []
        for path in FILES:
            tree = ast.parse(path.read_text(encoding="utf-8"))
            seen = {}
            for node in tree.body:
                if isinstance(node, ast.Import):
                    keys = [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) \
                        and node.module != "__future__":
                    keys = ["%s.%s" % (node.module, alias.name)
                            for alias in node.names
                            if alias.name != "*"]
                else:
                    continue
                for key in keys:
                    if key in seen:
                        problems.append(
                            "%s:%d استيراد مكرر %s (أولًا سطر %d)"
                            % (path.relative_to(ROOT), node.lineno,
                               key, seen[key]))
                    seen[key] = node.lineno
        self.assertEqual(problems, [])

    def test_no_unused_imports(self):
        problems = []
        for path in FILES:
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
            used = {node.id for node in ast.walk(tree)
                    if isinstance(node, ast.Name)}
            strings = " ".join(
                node.value for node in ast.walk(tree)
                if isinstance(node, ast.Constant)
                and isinstance(node.value, str))
            lines = source.splitlines()
            for lineno, full, bound in _imports(tree):
                if bound in used or bound in strings:
                    continue
                if "noqa" in lines[lineno - 1]:
                    continue
                problems.append(
                    "%s:%d استيراد غير مستخدم %s"
                    % (path.relative_to(ROOT), lineno, full))
        self.assertEqual(problems, [])


if __name__ == "__main__":
    unittest.main()
