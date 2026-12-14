#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""مرجع الأوامر العربي المولّد من help-ar (تحسينات 2026-12-13).

`docs/commands-ar.md` صفحة واحدة بكل إدخالات
``lib.help_ar.COMMANDS`` (أمر + وظيفة + مثال). تُولَّد بـ
``scripts/gen_commands_ar.py --write`` ويحرسها اختبار انحراف:
أي تعديل في help-ar بلا إعادة توليد يفشل الاختبار، فلا تتجمد
الصفحة عن الأوامر الحية.
"""

HEADER = (
    "<!-- Copyright 2026 aalhdydy550-ui "
    "(https://github.com/aalhdydy550-ui) -->\n"
    "<!-- Licensed under the PolyForm Noncommercial License "
    "1.0.0 — see LICENSE. -->\n"
    "<!-- Commercial use requires a separate licence — see "
    "LICENSE-COMMERCIAL-TEMPLATE.md. -->\n")


def render_commands_md(commands=None):
    """نص docs/commands-ar.md الكامل من إدخالات help-ar."""
    if commands is None:
        from lib import help_ar
        commands = help_ar.COMMANDS
    lines = [HEADER.rstrip("\n"), "",
             "# مرجع أوامر qisas-studio بالعربية", "",
             "صفحة مولّدة تلقائيًا من `lib/help_ar.py` — لا "
             "تعدّلها يدويًا؛ أعد توليدها بـ "
             "`python3 scripts/gen_commands_ar.py --write`.",
             "",
             "الإدخالات: %d (أوامر علوية وأوامر فرعية موثقة)."
             % len(commands), ""]
    from lib import command_groups
    for cmd, desc, example in commands:
        lines.append("## `%s`" % command_groups.display_name(cmd))
        lines.append("")
        lines.append(desc)
        lines.append("")
        lines.append("```sh")
        lines.append(example)
        lines.append("```")
        lines.append("")
    return "\n".join(lines)
