#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات مستخرج علاقات الكود — جولة Ibrahim ‏v0.1.67 (T6).

كل البيانات تركيبية في مجلدات مؤقتة؛ بلا شبكة وبلا لمس الشجرة
الحقيقية. تغطي: استخراج العقد والحواف، وحتمية المخرجات،
واستعلامات التقييم الخمسة (مستدعون/معتمدون/اختبارات تغطي/
مستوردون/مسار)، والملف المعطوب نحويًا، ورسائل الخطأ العربية.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import code_graph


def _write(root, rel, text):
    path = os.path.join(root, *rel.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def _fake_tree(root):
    """شجرة وهمية صغيرة تحاكي بنية الاستوديو (وحدات + اختبارات)."""
    _write(root, "lib/__init__.py", "")
    _write(root, "lib/beta.py", (
        "import json\n"
        "\n"
        "def helper(x):\n"
        "    return x + 1\n"
        "\n"
        "class Worker:\n"
        "    def run(self):\n"
        "        return helper(1)\n"
        "\n"
        "    def stop(self):\n"
        "        self.run()\n"
    ))
    _write(root, "lib/alpha.py", (
        "from lib import beta\n"
        "from lib.beta import helper\n"
        "\n"
        "def main():\n"
        "    return beta.helper(2) + helper(3)\n"
        "\n"
        "def lazy():\n"
        "    from lib import beta as b2\n"
        "    return b2.helper(4)\n"
    ))
    _write(root, "lib/gamma.py", (
        "import os\n"
        "\n"
        "def lonely():\n"
        "    return os.path.join('a', 'b')\n"
    ))
    _write(root, "studio.py", (
        "from lib import alpha\n"
        "\n"
        "def cmd_publish():\n"
        "    return alpha.main()\n"
    ))
    _write(root, "tests/test_alpha.py", (
        "from lib import alpha\n"
        "from lib.beta import helper\n"
        "\n"
        "def test_main():\n"
        "    assert alpha.main() == 6\n"
        "    assert helper(1) == 2\n"
    ))
    _write(root, "tests/test_beta.py", (
        "from lib import beta\n"
        "\n"
        "def test_helper():\n"
        "    assert beta.helper(0) == 1\n"
    ))
    _write(root, "lib/broken.py", "def broken(:\n")
    return root


class TestExtract(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        _fake_tree(self.tmp.name)
        self.graph = code_graph.extract_graph(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_nodes_modules_functions_classes(self):
        ids = {n["id"] for n in self.graph["nodes"]}
        self.assertIn("lib/alpha.py", ids)
        self.assertIn("lib/beta.py", ids)
        self.assertIn("lib/alpha.py:main", ids)
        self.assertIn("lib/beta.py:helper", ids)
        self.assertIn("lib/beta.py:Worker", ids)
        self.assertIn("lib/beta.py:Worker.run", ids)
        self.assertIn("studio.py:cmd_publish", ids)
        kinds = {n["id"]: n["kind"] for n in self.graph["nodes"]}
        self.assertEqual(kinds["lib/beta.py:Worker"], "class")
        self.assertEqual(kinds["lib/beta.py:Worker.run"], "method")
        self.assertEqual(kinds["lib/beta.py:helper"], "function")

    def test_import_edges_include_lazy_import(self):
        edges = {(e["from"], e["to"]) for e in self.graph["edges"]
                 if e["kind"] == "imports"}
        self.assertIn(("lib/alpha.py", "lib/beta.py"), edges)
        self.assertIn(("studio.py", "lib/alpha.py"), edges)
        self.assertIn(("tests/test_alpha.py", "lib/alpha.py"), edges)
        self.assertIn(("tests/test_alpha.py", "lib/beta.py"), edges)
        # الاستيراد الخارجي (json/os) لا يصير حافة داخلية.
        self.assertNotIn(("lib/beta.py", "json"), edges)
        self.assertNotIn(("lib/gamma.py", "os"), edges)

    def test_call_edges_resolved(self):
        edges = {(e["from"], e["to"]) for e in self.graph["edges"]
                 if e["kind"] == "calls"}
        self.assertIn(("lib/alpha.py:main", "lib/beta.py:helper"), edges)
        self.assertIn(("lib/alpha.py:lazy", "lib/beta.py:helper"), edges)
        self.assertIn(("studio.py:cmd_publish", "lib/alpha.py:main"), edges)
        self.assertIn(("lib/beta.py:Worker.run", "lib/beta.py:helper"),
                      edges)
        self.assertIn(("lib/beta.py:Worker.stop",
                       "lib/beta.py:Worker.run"), edges)
        # لا حافة مخترعة لمناداة مجهولة/مدمجة.
        self.assertNotIn(("lib/gamma.py:lonely", "os"), edges)

    def test_broken_file_skipped_and_recorded(self):
        self.assertEqual(self.graph["stats"]["files_skipped"], 1)
        self.assertEqual(len(self.graph["errors"]), 1)
        self.assertEqual(self.graph["errors"][0]["file"], "lib/broken.py")
        self.assertIn("lib/broken.py", str(self.graph["errors"][0]))

    def test_deterministic_output(self):
        first = code_graph.extract_graph(self.tmp.name)
        second = code_graph.extract_graph(self.tmp.name)
        dump = lambda g: json.dumps(g, ensure_ascii=False, indent=2,
                                    sort_keys=True)
        self.assertEqual(dump(first), dump(second))
        # الحتمية عبر الحفظ والتحميل أيضًا.
        path = os.path.join(self.tmp.name, "runs", "code-graph.json")
        code_graph.save_graph(first, path)
        loaded = code_graph.load_graph(path)
        self.assertEqual(dump(first), dump(loaded))

    def test_stats_counts(self):
        stats = self.graph["stats"]
        self.assertEqual(stats["files"], 7)
        self.assertGreater(stats["call_edges"], 0)
        self.assertGreater(stats["import_edges"], 0)


class TestQueries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        _fake_tree(self.tmp.name)
        self.graph = code_graph.extract_graph(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_callers_of_helper(self):
        callers = code_graph.callers_of(self.graph, "beta.helper")
        files = sorted({c["file"] for c in callers})
        self.assertEqual(files, ["lib/alpha.py", "lib/beta.py",
                                 "tests/test_alpha.py",
                                 "tests/test_beta.py"])
        # الاسم القصير وحده غامض (helper واحد هنا فقط) — يُحلّ أيضًا.
        self.assertEqual(
            code_graph.callers_files_of(self.graph, "helper"), files)
        # هدف مجهول → قائمة فارغة لا خطأ.
        self.assertEqual(code_graph.callers_of(self.graph, "no_such_fn"),
                         [])

    def test_dependents_and_importers_of_beta(self):
        self.assertEqual(
            code_graph.importers_of(self.graph, "lib/beta.py"),
            ["lib/alpha.py", "tests/test_alpha.py", "tests/test_beta.py"])
        self.assertEqual(
            code_graph.dependents_of(self.graph, "lib.beta"),
            ["lib/alpha.py", "tests/test_alpha.py", "tests/test_beta.py"])

    def test_tests_covering_alpha(self):
        self.assertEqual(
            code_graph.tests_covering(self.graph, "lib/alpha.py"),
            ["tests/test_alpha.py"])
        self.assertEqual(
            code_graph.tests_covering(self.graph, "lib.beta"),
            ["tests/test_alpha.py", "tests/test_beta.py"])

    def test_trace_path(self):
        path = code_graph.trace_path(
            self.graph, "studio.py:cmd_publish", "lib/beta.py:helper")
        self.assertEqual(path, ["studio.py:cmd_publish",
                                "lib/alpha.py:main",
                                "lib/beta.py:helper"])
        self.assertEqual(
            code_graph.trace_path(self.graph, "lib/gamma.py",
                                  "lib/beta.py:helper"), [])
        self.assertEqual(
            code_graph.trace_path(self.graph, "lib/alpha.py",
                                  "lib/alpha.py"),
            ["lib/alpha.py"])

    def test_find_publish_path_on_fake_tree(self):
        # الشجرة الوهمية بلا publish.py — يرجع بنية فارغة مع القيد
        # الموثّق، لا استثناء ولا مسار مخترع.
        result = code_graph.find_publish_path(self.graph)
        self.assertEqual(result["steps"], [])
        self.assertEqual(result["platforms"], [])
        self.assertEqual(len(result["missing_legs"]), 1)

    def test_summarize(self):
        summary = code_graph.summarize(self.graph)
        self.assertEqual(summary["files"], 7)
        self.assertEqual(summary["files_with_errors"], 1)


class TestErrorsAndIO(unittest.TestCase):
    def test_missing_root_arabic_error(self):
        with self.assertRaisesRegex(ValueError, "غير موجود"):
            code_graph.extract_graph("/tmp/لا-يوجد-أبدًا-xyz")

    def test_file_as_root_arabic_error(self):
        with tempfile.NamedTemporaryFile(suffix=".py") as fh:
            with self.assertRaisesRegex(ValueError, "ليس مجلدًا"):
                code_graph.extract_graph(fh.name)

    def test_load_missing_graph_arabic_error(self):
        with self.assertRaisesRegex(ValueError, "غير موجود"):
            code_graph.load_graph("/tmp/لا-يوجد-رسم-xyz.json")

    def test_load_invalid_graph_arabic_error(self):
        with tempfile.NamedTemporaryFile(
                "w", suffix=".json", delete=False) as fh:
            fh.write('{"nope": true}')
            path = fh.name
        try:
            with self.assertRaisesRegex(ValueError, "ليس رسم كود صالحًا"):
                code_graph.load_graph(path)
        finally:
            os.unlink(path)

    def test_write_graph_default_path(self):
        with tempfile.TemporaryDirectory() as root:
            _fake_tree(root)
            path, graph = code_graph.write_graph(root)
            self.assertEqual(
                path, os.path.join(root, "runs", "code-graph.json"))
            self.assertTrue(os.path.isfile(path))
            self.assertEqual(graph["stats"]["files"], 7)

    def test_stdlib_only_imports(self):
        # الوحدة نفسها بلا اعتماد جديد: استيراداتها قياسية فقط.
        import ast as _ast
        path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "lib", "code_graph.py")
        with open(path, encoding="utf-8") as fh:
            tree = _ast.parse(fh.read())
        imported = set()
        for node in _ast.walk(tree):
            if isinstance(node, _ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, _ast.ImportFrom):
                imported.add((node.module or "").split(".")[0])
        self.assertEqual(imported, {"ast", "json", "os"})


if __name__ == "__main__":
    unittest.main()
