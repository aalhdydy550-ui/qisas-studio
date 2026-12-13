#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""ولّد لوحة الاستوديو المحلية (HTML واحدة تُفتح كملف).

    python3 scripts/local_dashboard.py [--out PATH] [--json]

قراءة فقط وبلا شبكة: النسخة/الأوامر/الاختبارات/آخر أرقام
محلية/روابط تقارير. الافتراضي ~/workspace/studio/dashboard.html.
"""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))

from lib import local_dashboard


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=local_dashboard.DEFAULT_OUT,
                        help="مسار صفحة اللوحة")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    path, status = local_dashboard.generate(
        os.path.expanduser(args.out))
    if args.json:
        print(json.dumps({"path": path, "status": status},
                         ensure_ascii=False, indent=2))
    else:
        print("لوحة محلية: %s (v%s، %s أمرًا، %s اختبارًا)"
              % (path, status["version"], status["commands"],
                 status["tests"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
