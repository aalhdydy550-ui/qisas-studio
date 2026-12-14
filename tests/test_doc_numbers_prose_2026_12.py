# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""حارس نثر أعداد doctor — ج16، تقييم مستخدم جديد 2026-12-07.

`scripts/sync_doc_numbers.py` يزامن الأرقام في مواضع «الحالي» فقط،
فأعداد doctor القديمة في النثر (مثل «الأساسية 30، الإجمالي 34» في
README-AR.md) تتسرب من الحارس. هذا الاختبار يفشل على أي نثر قديم
لعدد الفحوصات في الوثائق الخمس المتزامنة.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

DOCS = [
    ROOT / "README.md",
    ROOT / "README-AR.md",
    ROOT / "README_EN.md",
    ROOT / "docs" / "getting-started.md",
    ROOT / "docs" / "getting-started-en.md",
]

# نثر قديم لعدد فحوصات doctor (كان 30 أساسية / 34 إجماليًا في
# 0.1.38؛ الحالي 36 أساسية / 40 إجماليًا).
STALE_PROSE = (
    "الأساسية 30",
    "الإجمالي 34",
    "34 فحص",
    "30 فحص",
    "34 checks",
    "30 checks",
)


class TestDoctorCountProse(unittest.TestCase):
    def test_no_stale_doctor_count_prose(self):
        for path in DOCS:
            text = path.read_text(encoding="utf-8")
            for phrase in STALE_PROSE:
                self.assertNotIn(
                    phrase, text,
                    "%s ما زال فيه نثر قديم لعدد فحوصات doctor: %r"
                    % (path.name, phrase))

    def test_current_doctor_count_present_ar(self):
        text = (ROOT / "README-AR.md").read_text(encoding="utf-8")
        self.assertIn("الإجمالي 40", text)

    def test_omniroute_loopback_bullet_not_duplicated(self):
        # انحدار مسح جودة 2026-12-14: سطرا أمان متطابقان
        # تقريبًا عن خادم OmniRoute في README-AR.md (الثاني
        # شامل للأول + التشغيل التلقائي) — يبقى واحد فقط.
        text = (ROOT / "README-AR.md").read_text(encoding="utf-8")
        self.assertEqual(
            text.count("127.0.0.1:20128` فقط (loopback)"), 1)


if __name__ == "__main__":
    unittest.main()
