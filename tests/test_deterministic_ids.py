#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبارات حتمية المعرّفات الدائمة — النمط 4.3 من مسح AlphaCLI.

القاعدة: أي معرّف دائم في الاستوديو (مفتاح تخزين مرحلة، بصمة
لقطة، معرّف مهمة في حالة جولة، مسار ملف ذاكرة) يجب أن يُشتق
بتجزئة حتمية (SHA-256 عبر ``hashlib``)، لا بالدالة المدمجة
``hash()`` — فهي عشوائية المفتاح لكل عملية (PYTHONHASHSEED)،
فكانت معرّفات Rust ``DefaultHasher`` تتغير كل إعادة تشغيل،
ونفس العطل يصيب Python.

الاختبارات:
1. ``test_persistent_ids_stable_across_hash_seeds`` — يشغّل
   عملية بايثون فرعية مرتين بـPYTHONHASHSEED مختلف (1 و2)
   تطبع المعرّفات الدائمة، ويقارنها؛ وضابط ``hash()`` يثبت
   أن البذرتين مختلفتان فعلًا (فلو تساوت البذور صار
   الاختبار فارغًا).
2. ``test_content_hash_matches_sha256`` — بصمة مرحلة تساوي
   SHA-256 القانونية داخل العملية نفسها.
3. ``test_no_builtin_hash_in_lib`` — انحدار سكوني (AST):
   لا استدعاء للدالة المدمجة ``hash()`` ولا تعريف
   ``__hash__`` مخصص في أي ملف ``lib/*.py`` ولا في
   ``studio.py``.
"""
import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lib import insights as insights_lib
from lib import memory_store as memory_store_lib
from lib import round_state as round_state_lib
from lib import stage_cache as stage_cache_lib

STUDIO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# كود المسبار: يُشغَّل في عملية فرعية مستقلة ويطبع JSON
# بالمعرّفات الدائمة. يتعمد استخدام hash() مرة واحدة كضابط
# فقط — ليثبت أن البذرتين مختلفتان فعلًا.
_PROBE_CODE = r"""
import json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
from lib import stage_cache, insights, round_state, memory_store
ids = {}
ids["stage_content_hash"] = stage_cache.content_hash(
    {"round": "alphacli", "task": "T9",
     "files": ["tests/test_deterministic_ids.py"]})
ids["stage_content_hash_ar"] = stage_cache.content_hash("نص عربي")
ids["stage_key"] = stage_cache.stage_key(
    "script", {"text": "نص عربي", "n": 3})
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "probe.bin")
    with open(p, "wb") as fh:
        fh.write(b"deterministic-id-probe\n")
    ids["file_hash"] = stage_cache.hash_file(p)
ids["snapshot_sha256"] = insights.snapshot_sha256(
    {"facebook": {"a": 1}, "youtube": None})
state = round_state.init_state(
    "alphacli-probe",
    [{"id": "T9", "title": "تدقيق", "owner": "worker"}])
ids["round_name"] = state["round"]
ids["task_ids"] = [t["id"] for t in state["tasks"]]
store = memory_store.MemoryStore("/tmp")
ids["safe_name"] = memory_store._safe_name("موضوع-اختبار")
ids["thread_path_tail"] = os.path.basename(
    store.thread_path("خيط-1"))
ids["probe_hash"] = hash("probe-4.3")
print(json.dumps(ids, ensure_ascii=False, sort_keys=True))
"""


def _run_probe(seed):
    """شغّل المسبار في عملية بايثون ببذرة تجزئة معطاة."""
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = str(seed)
    proc = subprocess.run(
        [sys.executable, "-c", _PROBE_CODE],
        cwd=STUDIO_ROOT, env=env, capture_output=True,
        text=True, timeout=120)
    if proc.returncode != 0:
        raise AssertionError(
            "فشل المسبار ببذرة %s: %s" % (seed, proc.stderr.strip()))
    return json.loads(proc.stdout.strip())


class TestDeterministicIds(unittest.TestCase):
    def test_persistent_ids_stable_across_hash_seeds(self):
        """المعرّفات الدائمة ثابتة عبر عمليتين ببذرتي تجزئة مختلفتين."""
        first = _run_probe(1)
        second = _run_probe(2)
        # الضابط: hash() المدمجة تختلف فعلًا بين البذرتين،
        # فالثبات أدناه حقيقي لا وهم بذرتين متساويتين.
        self.assertNotEqual(
            first["probe_hash"], second["probe_hash"],
            "ضابط hash() لم يختلف بين البذرتين — البذرتان "
            "متساويتان والاختبار فارغ")
        for key in sorted(first):
            if key == "probe_hash":
                continue
            self.assertEqual(
                first[key], second[key],
                "المعرّف الدائم %s تغيّر بين البذرتين: %r ≠ %r"
                % (key, first[key], second[key]))

    def test_content_hash_matches_sha256(self):
        """بصمة محتوى مرحلة = SHA-256 للتسلسل القانوني."""
        value = {"task": "T9", "files": ["a.py", "b.py"]}
        canonical = json.dumps(
            value, sort_keys=True, ensure_ascii=False,
            separators=(",", ":")).encode("utf-8")
        self.assertEqual(
            stage_cache_lib.content_hash(value),
            hashlib.sha256(canonical).hexdigest())

    def test_snapshot_sha256_matches_sha256(self):
        """بصمة لقطة الأداء = SHA-256 للبايتات القانونية."""
        raw = {"facebook": {"a": 1}, "youtube": None}
        self.assertEqual(
            insights_lib.snapshot_sha256(raw),
            hashlib.sha256(
                insights_lib.canonical_bytes(raw)).hexdigest())

    def test_round_task_ids_are_literal_not_hashed(self):
        """معرّفات مهام حالة الجولة نصوص حرفية لا مشتقة من تجزئة."""
        state = round_state_lib.init_state(
            "alphacli-probe",
            [{"id": "T9", "title": "تدقيق", "owner": "worker"}])
        self.assertEqual([t["id"] for t in state["tasks"]], ["T9"])
        self.assertEqual(state["round"], "alphacli-probe")

    def test_memory_paths_derive_from_sanitized_names(self):
        """مسارات الذاكرة من تنظيف الاسم (regex) لا من تجزئة."""
        with tempfile.TemporaryDirectory() as root:
            store = memory_store_lib.MemoryStore(root)
            self.assertEqual(
                os.path.basename(store.thread_path("خيط-1")),
                "خيط-1.md")
            self.assertEqual(
                memory_store_lib._safe_name("موضوع/اختبار"),
                "موضوع_اختبار")


class TestNoBuiltinHash(unittest.TestCase):
    """انحدار سكوني: لا hash() مدمجة في lib/ ولا studio.py."""

    def _scan_file(self, path):
        """أخطاء AST في ملف واحد: استدعاء hash() أو تعريف __hash__."""
        with open(path, encoding="utf-8") as fh:
            tree = ast.parse(fh.read(), filename=path)
        errors = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Name) and func.id == "hash":
                    errors.append("%s:%d: استدعاء hash() المدمجة"
                                  % (path, node.lineno))
                elif (isinstance(func, ast.Attribute)
                        and func.attr == "hash"
                        and isinstance(func.value, ast.Name)
                        and func.value.id == "builtins"):
                    errors.append("%s:%d: استدعاء builtins.hash()"
                                  % (path, node.lineno))
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                    and node.name == "__hash__":
                errors.append("%s:%d: تعريف __hash__ مخصص"
                              % (path, node.lineno))
        return errors

    def test_no_builtin_hash_in_lib(self):
        lib_dir = os.path.join(STUDIO_ROOT, "lib")
        errors = []
        for name in sorted(os.listdir(lib_dir)):
            if not name.endswith(".py"):
                continue
            errors.extend(
                self._scan_file(os.path.join(lib_dir, name)))
        self.assertEqual(errors, [], "؛ ".join(errors))

    def test_no_builtin_hash_in_studio_py(self):
        errors = self._scan_file(os.path.join(STUDIO_ROOT, "studio.py"))
        self.assertEqual(errors, [], "؛ ".join(errors))


if __name__ == "__main__":
    unittest.main()
