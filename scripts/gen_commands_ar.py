#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""توليد/فحص docs/commands-ar.md من lib/help_ar.py.

    python3 scripts/gen_commands_ar.py --write   # توليد
    python3 scripts/gen_commands_ar.py --check   # خروج 1 عند انحراف
"""
import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from lib import commands_doc

DOC = os.path.join(ROOT, "docs", "commands-ar.md")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    rendered = commands_doc.render_commands_md()
    if args.write:
        with open(DOC, "w", encoding="utf-8") as fh:
            fh.write(rendered)
        print("كُتب %s (%d حرفًا)" % (DOC, len(rendered)))
        return 0
    try:
        with open(DOC, encoding="utf-8") as fh:
            current = fh.read()
    except OSError:
        print("docs/commands-ar.md غير موجود — شغّل --write")
        return 1
    if current != rendered:
        print("docs/commands-ar.md منحرف عن help-ar — "
              "شغّل scripts/gen_commands_ar.py --write")
        return 1
    print("docs/commands-ar.md متزامن مع help-ar")
    return 0


if __name__ == "__main__":
    sys.exit(main())
