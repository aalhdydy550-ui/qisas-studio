#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس ترويسات الحقوق/الترخيص (أمر المستخدم 13 ديسمبر 2026:
«تحمي كل الملفات بحقوق الترخيص»).

كل ملف كود/توثيق أصلي في الاستوديو يحمل الترويسة الثلاثية
الموحدة (حقوق + PolyForm Noncommercial + قالب التجاري) في
أوله (بعد shebang/ترميز). المستثنى موثق أدناه: نصوص الترخيص
نفسها، تراخيص طرف ثالث، إعداد المستخدم الخاص، بيانات
الاختبار/العرض/الذاكرة، وREADMEات البيانات (ملك المنسقة).
"""
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HASH_HEADER = (
    "# Copyright 2026 aalhdydy550-ui "
    "(https://github.com/aalhdydy550-ui)\n"
    "# Licensed under the PolyForm Noncommercial License 1.0.0 "
    "— see LICENSE.\n"
    "# Commercial use requires a separate licence — see "
    "LICENSE-COMMERCIAL-TEMPLATE.md.\n")
HTML_HEADER = (
    "<!-- Copyright 2026 aalhdydy550-ui "
    "(https://github.com/aalhdydy550-ui) -->\n"
    "<!-- Licensed under the PolyForm Noncommercial License "
    "1.0.0 — see LICENSE. -->\n"
    "<!-- Commercial use requires a separate licence — see "
    "LICENSE-COMMERCIAL-TEMPLATE.md. -->\n")

# مجلدات تشغيل/بيئات متجاهَلة في .gitignore: ملف .md/.txt
# يولّده التشغيل فيها ليس ملف مشروع ولا يجب أن يُسقط الحارس.
SKIP_DIRS = {"__pycache__", "backups", "runs", "queue",
             "whisper-test-results", ".ruff_cache", ".git",
             "memory", ".gate-tmp"}  # مؤقتات بوابة قديمة
# مستثنى بقرار موثق: قانوني/طرف ثالث/خاص/بيانات
EXCLUDED = {
    "LICENSE", "LICENSE-COMMERCIAL-TEMPLATE.md",
    "lib/supertonic/LICENSE.txt", "assets/music/LICENSE.md",
    "config.yaml",  # إعداد مستخدم خاص (gitignored)
    "demo/story.txt",  # بيانات عرض
    "skills/library/README.md",  # README بيانات (ملك المنسقة)
}
EXCLUDED_PREFIXES = ("tests/fixtures/", "memory/")
CODE_EXTS = {".py", ".sh", ".js", ".yaml", ".yml", ".txt",
             ".toml"}
DOC_EXTS = {".md", ".html"}
# مستثنى بلا تعليقات ممكنة/بيانات: json/jsonl/log/lock/env
# وbinaries (apk/zip/ttf/wav/mp3/png/cube/ass) — لا ترويسة
# نصية تناسبها، وحقوقها محفوظة بملف LICENSE في الجذر.


def _in_scope(rel):
    if rel in EXCLUDED or rel.startswith(EXCLUDED_PREFIXES):
        return False
    ext = os.path.splitext(rel)[1]
    return ext in CODE_EXTS or ext in DOC_EXTS or rel == ".gitignore"


class TestLicenseHeaders(unittest.TestCase):
    def test_every_source_file_carries_full_header(self):
        missing = []
        checked = 0
        for root, dirs, files in os.walk(ROOT):
            dirs[:] = [d for d in dirs
                       if d not in SKIP_DIRS
                       and not d.startswith(".venv-")
                       and not d.endswith("-gate-tmp")
                       and not d.startswith("pre-push-gate-")]
            for name in files:
                path = os.path.join(root, name)
                rel = os.path.relpath(path, ROOT)
                if not _in_scope(rel):
                    continue
                checked += 1
                with open(path, encoding="utf-8",
                          errors="ignore") as fh:
                    head = fh.read(900)
                want = (HTML_HEADER
                        if rel.endswith((".md", ".html"))
                        else HASH_HEADER)
                if want not in head:
                    missing.append(rel)
        self.assertGreater(checked, 400)
        self.assertEqual(missing, [],
                         "ملفات بلا ترويسة كاملة: %s" % missing)

    def test_license_file_is_polyform_with_owner(self):
        with open(os.path.join(ROOT, "LICENSE"),
                  encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("PolyForm Noncommercial License 1.0.0", text)
        self.assertIn("Copyright 2026 aalhdydy550-ui", text)


if __name__ == "__main__":
    unittest.main()
