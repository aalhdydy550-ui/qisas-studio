#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عرض الإصدار بلغة بسيطة — بديل سطر «آخر مزامنة محفوظة…».

المصدر القديم: studio.py::remote_status_line يقرأ سجل مزامنة
محليًا (studio.muse-github-snapshot-sync.json بجانب مجلد
studio) ويطبع لغة داخلية («إدخالًا حقيقيًا في السجل المحلي —
بلا شبكة»). هنا نفس القراءة بلا شبكة، لكن العرض للمستخدم:
الإصدار + حالة التحديث بجملة واحدة وخطوة تالية واضحة.

توصيل المنسّق في studio.py:
    from lib import version_info
    state = version_info.read_sync_state(SYNC_LOG_PATH)
    print(version_info.format_version(VERSION, state))
    # و--json: version_info.version_dict(VERSION, state)
    # و--version في argparse: نفس format_version.
"""
import json

UPDATE_HINT = "python3 studio.py update --dry-run"


def read_sync_state(path):
    """اقرأ آخر مزامنة حقيقية من السجل المحلي، أو None.

    يرجع {"owner", "repo", "commit"} (commit أول 8 أحرف) أو
    None إن غاب السجل/فسد/خلا من إدخال حقيقي — ولا يفشل
    أبدًا. إدخالات «dddd…» قطع اختبار وهمية تُتخطى كما قبل.
    """
    try:
        with open(path, encoding="utf-8") as f:
            entries = json.load(f)
        if not isinstance(entries, list):
            return None
        real = [e for e in entries
                if isinstance(e, dict) and e.get("commit_sha")
                and set(str(e["commit_sha"])) != {"d"}]
        if not real:
            return None
        last = real[-1]
        return {"owner": last.get("owner") or "?",
                "repo": last.get("repo") or "?",
                "commit": str(last["commit_sha"])[:8]}
    except (OSError, ValueError, TypeError, KeyError):
        return None


def format_version(version, sync_state=None):
    """سطران بسيطان: الإصدار، ثم حالة التحديث والخطوة التالية."""
    lines = ["studio — الإصدار %s" % version]
    if sync_state:
        lines.append(
            "آخر نسخة محفوظة على GitHub: %s/%s (التزام %s). "
            "للتحقق من تحديث أحدث: %s"
            % (sync_state["owner"], sync_state["repo"],
               sync_state["commit"], UPDATE_HINT))
    else:
        lines.append(
            "حالة التحديث: غير معروفة من هذا الجهاز. "
            "للتحقق: %s" % UPDATE_HINT)
    return "\n".join(lines)


def version_dict(version, sync_state=None):
    """وثيقة --json: إصدار + حالة تحديث منظمة بلا لغة داخلية."""
    update = {"known": bool(sync_state), "check": UPDATE_HINT}
    if sync_state:
        update["repo"] = "%s/%s" % (sync_state["owner"],
                                    sync_state["repo"])
        update["commit"] = sync_state["commit"]
    return {"version": version, "update": update}
