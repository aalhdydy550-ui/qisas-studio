#!/usr/bin/env python3
# Copyright 2026 aalhdydy550-ui (https://github.com/aalhdydy550-ui)
# Licensed under the PolyForm Noncommercial License 1.0.0 — see LICENSE.
# Commercial use requires a separate licence — see LICENSE-COMMERCIAL-TEMPLATE.md.
"""عرض الإصدار بلغة بسيطة وصادقة — بلا ادعاء «الأحدث».

المصدر: سجل مزامنة محلي (studio.muse-github-snapshot-sync.json
بجانب مجلد studio) يكتبه سكربت الرفع. هذا السجل قد يتقادم:
دفعات لاحقة قد لا تُسجَّل فيه، فآخر إدخال فيه ليس بالضرورة
آخر نسخة على GitHub. لذلك العرض يقول «آخر مزامنة مسجلة
محليًا» مع تاريخها إن توفر، وينبّه أن نسخة أحدث قد توجد —
لا «آخر نسخة محفوظة على GitHub».

توصيل المنسّق في studio.py:
    from lib import version_info
    state = version_info.read_sync_state(SYNC_LOG_PATH)
    print(version_info.format_version(VERSION, state))
    # و--json: version_info.version_dict(VERSION, state)
    # و--version في argparse: نفس format_version.
"""
import datetime
import json
import os

UPDATE_HINT = "python3 studio.py update --dry-run"
# مفاتيح تاريخ محتملة في إدخال السجل (السجل الحالي بلا أيٍّ منها،
# فيُستخدم تاريخ آخر تعديل لملف السجل نفسه ويُسمّى باسمه).
_DATE_KEYS = ("synced_at", "pushed_at", "timestamp", "date",
              "created_at", "time")


def _entry_date(entry):
    """تاريخ الإدخال نفسه (YYYY-MM-DD) إن حمله، وإلا None."""
    for key in _DATE_KEYS:
        value = entry.get(key)
        if value:
            text = str(value).strip()
            # ISO كامل أو تاريخ فقط — نعرض اليوم وحده.
            if len(text) >= 10 and text[4] == "-" and text[7] == "-":
                return text[:10]
            return text
    return None


def read_sync_state(path):
    """اقرأ آخر مزامنة مسجلة محليًا من السجل، أو None.

    يرجع {"owner", "repo", "commit", "date", "date_is_log_mtime"}
    (commit أول 8 أحرف؛ date تاريخ الإدخال إن حمله، وإلا تاريخ
    آخر تعديل لملف السجل مع date_is_log_mtime=True ليُسمّى
    باسمه عند العرض) أو None إن غاب السجل/فسد/خلا من إدخال
    حقيقي — ولا يفشل أبدًا. إدخالات «dddd…» قطع اختبار وهمية
    تُتخطى كما قبل. هذا آخر ما سُجّل محليًا، لا ادعاء أنه
    الأحدث على GitHub.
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
        date = _entry_date(last)
        date_is_log_mtime = False
        if date is None:
            try:
                date = datetime.date.fromtimestamp(
                    os.path.getmtime(path)).isoformat()
                date_is_log_mtime = True
            except OSError:
                date = None
        return {"owner": last.get("owner") or "?",
                "repo": last.get("repo") or "?",
                "commit": str(last["commit_sha"])[:8],
                "date": date,
                "date_is_log_mtime": date_is_log_mtime}
    except (OSError, ValueError, TypeError, KeyError):
        return None


def format_version(version, sync_state=None):
    """سطران بسيطان: الإصدار، ثم آخر مزامنة مسجلة محليًا.

    بلا ادعاء أن المسجل محليًا هو الأحدث على GitHub — قد توجد
    نسخة أحدث لم تُسجَّل في هذا الجهاز، والتحقق بالأمر المذكور.
    """
    lines = ["studio — الإصدار %s" % version]
    if sync_state:
        detail = "التزام %s" % sync_state["commit"]
        if sync_state.get("date"):
            if sync_state.get("date_is_log_mtime"):
                detail += ("؛ آخر تحديث للسجل المحلي بتاريخ %s"
                           % sync_state["date"])
            else:
                detail += " بتاريخ %s" % sync_state["date"]
        lines.append(
            "آخر مزامنة مسجلة محليًا: %s/%s (%s) — قد توجد نسخة "
            "أحدث على GitHub لم تُسجَّل هنا. للتحقق: %s"
            % (sync_state["owner"], sync_state["repo"],
               detail, UPDATE_HINT))
    else:
        lines.append(
            "حالة التحديث: غير معروفة من هذا الجهاز. "
            "للتحقق: %s" % UPDATE_HINT)
    return "\n".join(lines)


def version_dict(version, sync_state=None):
    """وثيقة --json: إصدار + آخر مزامنة مسجلة محليًا منظمة.

    known تعني «يوجد سجل محلي» لا «هذا الأحدث»؛ may_be_stale
    صريحة حتى لا يقرأ مستهلك JSON الالتزام كأحدث نسخة.
    """
    update = {"known": bool(sync_state), "check": UPDATE_HINT}
    if sync_state:
        update["repo"] = "%s/%s" % (sync_state["owner"],
                                    sync_state["repo"])
        update["commit"] = sync_state["commit"]
        update["source"] = "local_sync_log"
        update["may_be_stale"] = True
        if sync_state.get("date"):
            update["date"] = sync_state["date"]
            update["date_is_log_mtime"] = bool(
                sync_state.get("date_is_log_mtime"))
    return {"version": version, "update": update}
