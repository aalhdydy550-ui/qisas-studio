#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""تدقيق الأوامر الميتة واختبار استرجاع النسخ الاحتياطي.

    python3 scripts/command_audit.py [--restore-test]

تقرير فقط — لا حذف أوامر. --restore-test يستعيد أحدث لقطة
أسبوعية في مجلد مؤقت ويتحقق منها ثم ينظّف.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import backup_restore, command_audit


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--restore-test", action="store_true")
    args = parser.parse_args(argv)
    if args.restore_test:
        result = backup_restore.verify_restore()
        print(backup_restore.format_result(result))
        return 0 if result["ok"] else 1
    print(command_audit.format_audit(command_audit.audit()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
