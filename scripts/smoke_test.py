#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""اختبار دخان يومي — فيديو تجريبي صغير قبل مواعيد النشر.

    python3 scripts/smoke_test.py [--out-dir DIR] [--json]

خروج 0 عند النجاح و1 عند أي فشل (الكرون يبلّغ عند الفشل فقط).
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import smoke_test


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out-dir",
                        default=os.path.expanduser(
                            "~/workspace/videos/smoke-test"))
    parser.add_argument("--model", help="نموذج Piper (افتراضي كريم)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    result = smoke_test.run_smoke(
        os.path.expanduser(args.out_dir), model=args.model)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(smoke_test.format_smoke(result))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
