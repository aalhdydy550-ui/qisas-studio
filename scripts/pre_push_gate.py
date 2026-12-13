#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""بوابة ما قبل الدفع — شغّلها قبل كل push-files (AGENTS.md §9).

بلا وسيطات: تفحص الملفات المعدّلة منذ علامة آخر دفع وتشغّل
مجموعات الاختبار المتأثرة + عدّ الأوامر + الترخيص + help-ar.
أي فشل = خروج 1 ولا دفع. بعد دفع ناجح متحقق: ``--mark``.
"""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import pre_push_gate as gate


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="بوابة اختبار ما قبل الدفع")
    parser.add_argument("--root", default=os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))),
        help="جذر الاستوديو")
    parser.add_argument("--since", default=None,
                        help="بداية النافذة: \"2026-12-13 17:34\"")
    parser.add_argument("--files", default=None,
                        help="ملفات صريحة مفصولة بفواصل")
    parser.add_argument("--marker", default=gate.DEFAULT_MARKER,
                        help="مسار علامة آخر دفع")
    parser.add_argument("--mark", action="store_true",
                        help="حدّث العلامة الآن (بعد دفع ناجح فقط)")
    parser.add_argument("--dry-run", action="store_true",
                        help="اعرض الخطة بلا تشغيل اختبارات")
    args = parser.parse_args(argv)

    if args.mark:
        path = gate.write_marker(args.marker)
        print("حُدّثت علامة آخر دفع: %s (%s)"
              % (path, time.strftime("%Y-%m-%d %H:%M:%S")))
        return 0

    if args.files:
        changed = [f.strip() for f in args.files.split(",")
                   if f.strip()]
    else:
        if args.since:
            since = gate.parse_since(args.since)
        else:
            since = gate.read_marker(args.marker)
            if since is None:
                print("لا علامة دفع سابقة في %s — مرّر --since "
                      "صريحًا أول مرة، وبعد أول دفع ناجح "
                      "شغّل --mark. البوابة لا تخمّن."
                      % args.marker)
                return 1
        changed = gate.changed_since(args.root, since)

    print("ملفات معدّلة منذ آخر دفع: %d" % len(changed))
    for rel in changed:
        print("  - %s" % rel)
    modules, uncovered = gate.map_tests(args.root, changed)
    print("مجموعات الاختبار المتأثرة: %d" % len(modules))
    for module in modules:
        print("  * %s" % module)
    if uncovered:
        print("تحذير: ملفات lib بلا اختبار مرتبط:")
        for rel in uncovered:
            print("  ! %s" % rel)
    if args.dry_run:
        print("وضع جاف — لم تُشغَّل اختبارات.")
        return 0
    result = gate.run_gate(args.root, changed)
    if not result["ok"]:
        print("فشلت بوابة ما قبل الدفع (كود %d) — لا تدفع. "
              "أصلح الفشل ثم أعد البوابة."
              % result["returncode"])
        return 1
    print("نجحت بوابة ما قبل الدفع — الدفع مسموح، وبعده "
          "شغّل: python3 scripts/pre_push_gate.py --mark")
    return 0


if __name__ == "__main__":
    sys.exit(main())
