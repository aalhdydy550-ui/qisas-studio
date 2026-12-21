#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""أرشفة الفيديوهات القديمة — الافتراضي جرد جاف بلا لمس.

    python3 scripts/archive_videos.py                 # جرد فقط
    python3 scripts/archive_videos.py --older-than 21
    python3 scripts/archive_videos.py --execute       # نقل فعلي
    python3 scripts/archive_videos.py --restore MANIFEST.json

النقل قابل للاسترجاع بالبيان، ولا حذف نهائي أبدًا.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import video_archive as va


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="جرد/أرشفة فيديوهات قديمة")
    parser.add_argument("--root", default=va.DEFAULT_ROOT)
    parser.add_argument("--archive", default=va.DEFAULT_ARCHIVE)
    parser.add_argument("--older-than", type=float, default=14,
                        help="أقدم من (أيام) — الافتراضي 14")
    parser.add_argument("--min-size-mb", type=float, default=5,
                        help="أكبر من (MB) — الافتراضي 5")
    parser.add_argument("--execute", action="store_true",
                        help="انقل فعليًا (بلا هذا جرد جاف فقط)")
    parser.add_argument("--restore", default=None,
                        help="استرجع من بيان أرشفة")
    args = parser.parse_args(argv)

    if args.restore:
        result = va.restore_from_manifest(
            args.restore, archive_root=args.archive,
            root=args.root)
        print("استرُجع %d ملفًا، ورُفض %d"
              % (len(result["restored"]), len(result["refused"])))
        for item in result["refused"]:
            print("  ! %s — %s" % (item["rel"], item["reason"]))
        return 0 if not result["refused"] else 1

    report = va.inventory(args.root,
                          older_than_days=args.older_than,
                          min_size_mb=args.min_size_mb)
    print("كل الفيديوهات: %d ملفًا، %s"
          % (report["total_videos"],
             va.format_bytes(report["total_bytes"])))
    print("مرشحون للأرشفة (أقدم من %.0f يوم وأكبر من %.0f MB): "
          "%d ملفًا، %s"
          % (args.older_than, args.min_size_mb,
             report["candidate_count"],
             va.format_bytes(report["candidate_bytes"])))
    for cand in report["candidates"][:30]:
        print("  %8s  %5.1f يوم  %s"
              % (va.format_bytes(cand["size_bytes"]),
                 cand["age_days"], cand["rel"]))
    if report["candidate_count"] > 30:
        print("  … و%d ملفًا آخر"
              % (report["candidate_count"] - 30))
    for item in report.get("protected") or []:
        print("  محمي (مرجع حي): %s — %s"
              % (item["rel"], item["reference"]))
    if not args.execute:
        print("جرد جاف — لم يُلمس أي ملف. للتنفيذ: --execute")
        return 0
    result = va.archive_candidates(report, args.archive)
    print("أُرشف %d ملفًا، ورُفض %d. البيان: %s"
          % (len(result["moved"]), len(result["refused"]),
             result["manifest"]))
    for item in result["refused"]:
        print("  ! %s — %s" % (item["rel"], item["reason"]))
    return 0 if not result["refused"] else 1


if __name__ == "__main__":
    sys.exit(main())
