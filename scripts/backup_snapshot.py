#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""لقطة نسخ احتياطي أسبوعية للاستوديو — بلا أسرار.

    python3 scripts/backup_snapshot.py [--out-dir DIR] [--keep 4]
                                       [--json]

لقطة tar.gz في ~/workspace/backups/ ببصمة SHA-256 بجانبها،
واحتفاظ بآخر 4. خروج 0 عند النجاح و1 عند أي فشل (الكرون
الأسبوعي صامت عند النجاح ويبلّغ عند الفشل فقط).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import backup_snapshot


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",
                        default=backup_snapshot.DEFAULT_OUT_DIR)
    parser.add_argument("--keep", type=int,
                        default=backup_snapshot.KEEP)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = backup_snapshot.make_snapshot(
            out_dir=os.path.expanduser(args.out_dir), keep=args.keep)
    except (backup_snapshot.SnapshotError, OSError) as exc:
        print("FAIL: %s" % exc, file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("لقطة أسبوعية: %s (%.1f MB، %d ملفًا، فحص أسرار "
              "نظيف، sha256 %s…)"
              % (report["path"], report["size_bytes"] / 1e6,
                 report["files"], report["sha256"][:12]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
